"""作者 CRUD、作者类型去重、统计与删除级联（R-028 / R-029 / R-030）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database

COMIC = 201
ANIME = 203
AV = 204
EPISODE = 606
DATA_DIR = 402


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/authors", json=payload)
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_author_dedupes_types_and_exposes_detail(client: TestClient) -> None:
    created = _create(
        client,
        name="  白井悠  ",
        favorite_status_id=601,
        deadline="2026-01-31",
        remark="第一批作者",
        type_ids=[COMIC, COMIC, ANIME],
    )
    assert created["name"] == "白井悠"
    assert created["favorite_status_label"] == "完全"
    assert [item["id"] for item in created["types"]] == [COMIC, ANIME]  # type: ignore[index]

    detail = client.get(f"/api/authors/{created['id']}")
    assert detail.status_code == 200
    assert detail.json()["deadline"] == "2026-01-31"

    logs = client.get("/api/logs").json()["items"]
    created_log = next(item for item in logs if item["summary"] == "新增作者：白井悠")
    content = client.get(f"/api/logs/{created_log['id']}").json()["content"]
    assert "作者类型: 漫画（COMIC）、动画（ANIME）" in content
    assert "执行后：" in content


def test_author_type_must_be_first_level_resource_type(client: TestClient) -> None:
    response = client.post("/api/authors", json={"name": "甲", "type_ids": [999]})
    assert response.status_code == 400, response.text
    assert response.json()["code"] == "author_invalid"

    response = client.post("/api/authors", json={"name": "乙", "type_ids": [EPISODE]})
    assert response.status_code == 400, response.text


def test_list_filter_and_favorite_stats(client: TestClient) -> None:
    _create(client, name="完全甲", favorite_status_id=601, type_ids=[COMIC])
    _create(client, name="完全乙", favorite_status_id=601, type_ids=[ANIME])
    _create(client, name="部分丙", favorite_status_id=602, type_ids=[COMIC, ANIME])
    _create(client, name="未知丁", favorite_status_id=603)

    stats = client.get("/api/authors/stats").json()
    assert stats == {"total": 4, "complete": 2, "partial": 1, "unknown": 1, "untagged": 0}

    comic = client.get("/api/authors", params={"type_id": COMIC}).json()
    assert {item["name"] for item in comic["items"]} == {"完全甲", "部分丙"}

    keyword = client.get("/api/authors", params={"keyword": "丙"}).json()
    assert keyword["total"] == 1
    assert keyword["items"][0]["types"][1]["label"] == "动画"

    partial = client.get("/api/authors", params={"favorite_status_id": 602}).json()
    assert partial["total"] == 1


def test_update_author_replaces_types_and_writes_diff_log(client: TestClient) -> None:
    created = _create(client, name="旧名", type_ids=[COMIC])
    response = client.patch(
        f"/api/authors/{created['id']}",
        json={"name": "新名", "type_ids": [ANIME], "remark": ""},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "新名"
    assert [item["id"] for item in body["types"]] == [ANIME]

    logs = client.get("/api/logs").json()["items"]
    entry = next(item for item in logs if "编辑作者：新名" in item["summary"])
    assert entry["summary"] == "编辑作者：新名"
    content = client.get(f"/api/logs/{entry['id']}").json()["content"]
    assert "执行前：" in content and "执行后：" in content
    assert "名称: 旧名" in content
    assert "名称: 新名" in content
    assert "作者类型: 漫画（COMIC）" in content
    assert "作者类型: 动画（ANIME）" in content


def _seed_author_tree(client: TestClient, database: Database, author_id: int) -> None:
    response = client.post(
        "/api/resources",
        json={
            "title": "作品",
            "type_id": AV,
            "author_id": author_id,
            "extras": [{"field_id": 701, "value": "主演"}],
        },
    )
    assert response.status_code == 201, response.text
    root_id = int(response.json()["id"])

    with database.transaction() as conn:
        conn.execute(
            "INSERT INTO resource (code, title, type_id, author_id, parent_id, level)"
            " VALUES ('AV_000002', '剧集', ?, ?, ?, 1)",
            (AV, author_id, root_id),
        )
        child_id = int(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])
        conn.execute(
            "INSERT INTO resource_extra (resource_id, field_id, value) VALUES (?, 701, '子')",
            (child_id,),
        )


def test_delete_author_cascades_resources_children_and_extras(
    client: TestClient, database: Database
) -> None:
    created = _create(client, name="待删作者", type_ids=[AV])
    author_id = int(str(created["id"]))
    _seed_author_tree(client, database, author_id)

    preview = client.get(f"/api/authors/{author_id}/delete-preview").json()
    assert preview == {
        "author": {"id": author_id, "name": "待删作者"},
        "root_resources": 1,
        "child_resources": 1,
        "types": 1,
        "files": 0,
    }

    deleted = client.post("/api/authors/delete", json={"ids": [author_id, 999999]})
    assert deleted.status_code == 200, deleted.text
    body = deleted.json()
    assert body["deleted"] == [author_id]
    assert body["root_resources"] == 1
    assert body["child_resources"] == 1
    assert body["files_deleted"] == []
    assert body["files_skipped"] == []
    assert body["skipped"] == [{"id": 999999, "name": "", "reason": "作者不存在"}]

    assert client.get(f"/api/authors/{author_id}").status_code == 404
    assert client.get("/api/resources").json()["total"] == 0
    with database.session() as conn:
        extras = conn.execute("SELECT COUNT(*) AS total FROM resource_extra").fetchone()
        types = conn.execute(
            "SELECT COUNT(*) AS total FROM author_type WHERE author_id = ?", (author_id,)
        ).fetchone()
    assert extras["total"] == 0
    assert types["total"] == 0


def _use_data_dir(client: TestClient, path: Path) -> None:
    path.mkdir()
    response = client.post(
        "/api/configs", json={"path": str(path), "type_id": DATA_DIR, "is_main": True}
    )
    assert response.status_code == 201, response.text


def test_delete_author_removes_files_inside_data_dir_and_skips_outside(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    data_dir = tmp_path / "media"
    _use_data_dir(client, data_dir)
    created = _create(client, name="带文件作者", type_ids=[AV])
    author_id = int(str(created["id"]))
    _seed_author_tree(client, database, author_id)

    inside = data_dir / "AV_000001.zip"
    inside.write_text("x", encoding="utf-8")
    outside = tmp_path / "外部" / "AV_000002.zip"
    outside.parent.mkdir()
    outside.write_text("x", encoding="utf-8")
    with database.transaction() as conn:
        ids = [int(row["id"]) for row in conn.execute("SELECT id FROM resource ORDER BY id")]
        conn.execute("UPDATE resource SET file_path = ? WHERE id = ?", (str(inside), ids[0]))
        conn.execute("UPDATE resource SET file_path = ? WHERE id = ?", (str(outside), ids[1]))

    preview = client.get(f"/api/authors/{author_id}/delete-preview").json()
    assert preview["files"] == 1

    body = client.post("/api/authors/delete", json={"ids": [author_id]}).json()
    assert body["deleted"] == [author_id]
    assert body["files_deleted"] == [str(inside)]
    assert body["files_skipped"] == [{"path": str(outside), "reason": "不在数据目录内，文件未删除"}]
    assert not inside.exists()
    assert outside.is_file()


def test_batch_fill_updates_only_given_fields(client: TestClient) -> None:
    first = _create(client, name="甲", type_ids=[COMIC])
    second = _create(client, name="乙")

    response = client.post(
        "/api/authors/batch",
        json={
            "ids": [first["id"], second["id"], 9999],
            "favorite_status_id": 602,
            "deadline": "2026-06-30",
            "type_ids": [ANIME],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["updated"] == [first["id"], second["id"]]
    assert body["skipped"] == [{"id": 9999, "name": "", "reason": "作者不存在"}]

    detail = client.get(f"/api/authors/{first['id']}").json()
    assert detail["favorite_status_label"] == "部分"
    assert detail["deadline"] == "2026-06-30"
    assert [item["id"] for item in detail["types"]] == [ANIME]
    assert detail["name"] == "甲"

    logs = client.get("/api/logs", params={"keyword": "批量填写作者"}).json()["items"]
    assert logs[0]["summary"] == "批量填写作者：2 条"
    content = client.get(f"/api/logs/{logs[0]['id']}").json()["content"]
    assert "条目: 2 位" in content
    assert "收藏状态: 部分" in content
    assert "作者类型: 动画（ANIME）" in content
    assert "跳过: 1 位" in content


def test_batch_fill_requires_at_least_one_field(client: TestClient) -> None:
    created = _create(client, name="丙")
    response = client.post("/api/authors/batch", json={"ids": [created["id"]]})

    assert response.status_code == 400
    assert response.json()["message"] == "请选择要填写的字段"


def test_blank_name_returns_400(client: TestClient) -> None:
    response = client.post("/api/authors", json={"name": "   "})

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "author_invalid"
    assert client.get("/api/authors").json()["total"] == 0


def test_unknown_favorite_status_returns_400(client: TestClient) -> None:
    response = client.post("/api/authors", json={"name": "甲", "favorite_status_id": 999})

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "author_invalid"
    assert client.get("/api/authors").json()["total"] == 0
