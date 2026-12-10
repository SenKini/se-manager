"""资源 API（T008）：新增、校验、列表、编号与文件类型自动维护。"""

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
EPISODE = 606


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/resources", json={"title": "测试资源", **payload})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_resource_allocates_code(client: TestClient) -> None:
    body = _create(client, type_id=COMIC)
    assert body["code"] == "COMIC_000001"
    assert body["title"] == "测试资源"
    assert body["type_label"] == "漫画"
    assert body["file_type_id"] is None

    second = _create(client, type_id=COMIC)
    assert second["code"] == "COMIC_000002"


def test_create_requires_title(client: TestClient) -> None:
    response = client.post("/api/resources", json={"title": "  ", "type_id": COMIC})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_create_rejects_unknown_type(client: TestClient) -> None:
    response = client.post("/api/resources", json={"title": "x", "type_id": 9999})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_create_detects_directory_and_file(client: TestClient, tmp_path: Path) -> None:
    folder = tmp_path / "作品"
    folder.mkdir()
    cover = tmp_path / "cover.jpg"
    cover.write_text("x", encoding="utf-8")
    directory = _create(client, type_id=COMIC, file_path=str(folder))
    file_body = _create(client, type_id=COMIC, file_path=str(cover))

    assert directory["file_type_id"] == 302
    assert directory["file_path"] == str(folder.resolve())
    assert file_body["file_type_id"] == 301


def test_create_moves_directory_with_dots_without_truncating(
    client: TestClient, tmp_path: Path
) -> None:
    data_dir = tmp_path / "data"
    response = client.post(
        "/api/configs", json={"path": str(data_dir), "type_id": 402, "is_main": True}
    )
    assert response.status_code == 201, response.text
    folder = tmp_path / "第1集.2.5.1"
    folder.mkdir()
    (folder / "01.mp4").write_text("a", encoding="utf-8")

    body = _create(client, type_id=COMIC, file_path=str(folder))

    moved = data_dir / "COMIC_000001"
    assert body["file_path"] == str(moved)
    assert moved.is_dir()
    assert not (data_dir / "COMIC_000001.1").exists()


def test_list_filters_by_type_and_keyword(client: TestClient) -> None:
    _create(client, type_id=COMIC, title="漫画甲")
    _create(client, type_id=204, title="影片乙")

    all_items = client.get("/api/resources").json()
    comics = client.get("/api/resources", params={"type_id": COMIC}).json()
    keyword = client.get("/api/resources", params={"keyword": "影片"}).json()

    assert all_items["total"] == 2
    assert comics["total"] == 1
    assert comics["items"][0]["code"] == "COMIC_000001"
    assert keyword["total"] == 1
    assert keyword["items"][0]["type_key"] == "AV"


def test_list_filters_by_correction_and_author(client: TestClient) -> None:
    """R-012：修正情况可单筛，也能与作者取交集。"""
    author = client.post("/api/authors", json={"name": "筛选作者"}).json()
    _create(client, type_id=COMIC, title="修正甲", correction_id=501, author_id=author["id"])
    _create(client, type_id=COMIC, title="无修乙", correction_id=502, author_id=author["id"])

    corrected = client.get("/api/resources", params={"correction_id": 501}).json()
    assert corrected["total"] == 1
    assert corrected["items"][0]["title"] == "修正甲"

    combined = client.get(
        "/api/resources", params={"correction_id": 501, "author_id": author["id"]}
    ).json()
    assert combined["total"] == 1

    empty = client.get(
        "/api/resources", params={"correction_id": 503, "author_id": author["id"]}
    ).json()
    assert empty["total"] == 0


def test_get_detail_returns_404_for_missing(client: TestClient) -> None:
    response = client.get("/api/resources/123456")
    assert response.status_code == 404
    assert response.json()["code"] == "resource_not_found"


def test_patch_updates_title_and_path(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, type_id=COMIC)
    folder = tmp_path / "目录"
    folder.mkdir()

    response = client.patch(
        f"/api/resources/{created['id']}",
        json={"title": "改名后", "file_path": str(folder)},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "改名后"
    assert body["code"] == created["code"]
    assert body["file_type_id"] == 302


def test_patch_missing_resource_returns_404(client: TestClient) -> None:
    response = client.patch("/api/resources/9999", json={"title": "x"})
    assert response.status_code == 404


def test_create_child_under_parent(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=COMIC, file_path=str(parent_dir), title="父资源")
    child_path = parent_dir / "ch1.cbz"
    child_path.write_bytes(b"x")

    child = _create(
        client,
        type_id=COMIC,
        title="第一话",
        parent_id=parent["id"],
        file_path=str(child_path),
    )

    assert child["parent_id"] == parent["id"]
    assert child["level"] == 1
    listing = client.get("/api/resources").json()
    assert listing["total"] == 1
    children = client.get(f"/api/resources/{parent['id']}/children").json()
    assert children["total"] == 1
    assert children["items"][0]["code"] == child["code"]


def test_child_can_pick_third_level_type(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "动画父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=203, file_path=str(parent_dir), title="动画父资源")
    child_path = parent_dir / "ep01.mkv"
    child_path.write_bytes(b"x")

    child = _create(
        client,
        type_id=606,
        title="第一集",
        parent_id=parent["id"],
        file_path=str(child_path),
    )
    assert child["type_id"] == 606
    assert child["type_label"] == "剧集"
    assert str(child["code"]).startswith("episode_")

    wrong = client.patch(f"/api/resources/{child['id']}", json={"type_id": COMIC})
    assert wrong.status_code == 400
    assert "上级类型" in wrong.json()["message"]

    inherited = client.patch(f"/api/resources/{child['id']}", json={"type_id": 203})
    assert inherited.status_code == 200
    assert inherited.json()["type_id"] == 203


def test_create_child_outside_parent_directory_rejected(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=COMIC, file_path=str(parent_dir))
    outside = tmp_path / "外部.cbz"
    outside.write_bytes(b"x")

    response = client.post(
        "/api/resources",
        json={
            "title": "越界二级",
            "type_id": COMIC,
            "parent_id": parent["id"],
            "file_path": str(outside),
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_file_parent_cannot_have_children(client: TestClient, tmp_path: Path) -> None:
    cover = tmp_path / "cover.cbz"
    cover.write_bytes(b"x")
    parent = _create(client, type_id=COMIC, file_path=str(cover), title="单文件资源")
    assert parent["file_type_id"] == 301

    response = client.post(
        "/api/resources",
        json={"title": "二级", "type_id": COMIC, "parent_id": parent["id"]},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "单文件资源不能包含二级资源"


def test_delete_parent_cascades_children_and_extras(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    parent_dir = tmp_path / "父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=COMIC, file_path=str(parent_dir))
    child_path = parent_dir / "ch1.cbz"
    child_path.write_bytes(b"x")
    child = _create(
        client,
        type_id=COMIC,
        title="第一话",
        parent_id=parent["id"],
        file_path=str(child_path),
    )
    with database.transaction() as conn:
        conn.execute(
            "INSERT INTO resource_extra (resource_id, field_id, value) VALUES (?, ?, ?)",
            (child["id"], 701, "12"),
        )

    response = client.post("/api/resources/delete", json={"ids": [parent["id"], 9999]})

    assert response.status_code == 200
    body = response.json()
    assert body["deleted"] == [parent["id"]]
    assert body["cascaded"] == [child["id"]]
    assert body["skipped"] == [{"id": 9999, "reason": "资源不存在"}]
    assert client.get("/api/resources").json()["total"] == 0
    with database.session() as conn:
        assert conn.execute("SELECT COUNT(*) AS total FROM resource_extra").fetchone()["total"] == 0
    logs = client.get("/api/logs", params={"keyword": "删除资源"}).json()["items"]
    log_id = logs[0]["id"]  # type: ignore[union-attr]
    content = client.get(f"/api/logs/{log_id}").json()["content"]
    assert content.startswith("删除资源：COMIC_000001")
    assert "二级资源: 1 条" in content


def test_list_filters_by_author_and_date(client: TestClient) -> None:
    author = client.post("/api/authors", json={"name": "某作者"}).json()
    _create(client, type_id=COMIC, title="命中", author_id=author["id"], date="2025-03-01")
    _create(client, type_id=COMIC, title="别家", date="2025-03-01")
    _create(client, type_id=COMIC, title="太早", author_id=author["id"], date="2024-12-31")

    by_author = client.get("/api/resources", params={"author_id": author["id"]}).json()
    by_date = client.get(
        "/api/resources", params={"date_from": "2025-01-01", "date_to": "2025-12-31"}
    ).json()
    both = client.get(
        "/api/resources",
        params={"author_id": author["id"], "date_from": "2025-01-01", "date_to": "2025-12-31"},
    ).json()

    assert {item["title"] for item in by_author["items"]} == {"命中", "太早"}
    assert {item["title"] for item in by_date["items"]} == {"命中", "别家"}
    assert [item["title"] for item in both["items"]] == ["命中"]


def test_batch_fill_updates_only_given_fields(client: TestClient) -> None:
    author = client.post("/api/authors", json={"name": "批量作者"}).json()
    first = _create(client, type_id=COMIC, title="第一条")
    second = _create(client, type_id=COMIC, title="第二条")

    response = client.post(
        "/api/resources/batch",
        json={
            "ids": [first["id"], second["id"], 9999],
            "type_id": 203,
            "author_id": author["id"],
            "date": "2026-02-01",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["updated"] == [first["id"], second["id"]]
    assert body["skipped"] == [{"id": 9999, "reason": "资源不存在"}]

    detail = client.get(f"/api/resources/{first['id']}").json()
    assert detail["type_label"] == "动画"
    assert detail["author_name"] == "批量作者"
    assert detail["date"] == "2026-02-01"
    assert detail["title"] == "第一条"

    logs = client.get("/api/logs", params={"keyword": "批量填写资源"}).json()["items"]
    assert logs[0]["summary"] == "批量填写资源：2 条"
    content = client.get(f"/api/logs/{logs[0]['id']}").json()["content"]
    assert "编号: COMIC_000001、COMIC_000002" in content
    assert "跳过: 1 条" in content
    assert "类型: 动画（ANIME）" in content
    assert "作者: 批量作者" in content


def test_batch_fill_requires_at_least_one_field(client: TestClient) -> None:
    created = _create(client, type_id=COMIC)
    response = client.post("/api/resources/batch", json={"ids": [created["id"]]})

    assert response.status_code == 400
    assert response.json()["message"] == "请选择要填写的字段"


def test_child_code_prefix_keeps_key_casing(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "剧集父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=203, file_path=str(parent_dir), title="动画父资源")
    child_path = parent_dir / "01.mkv"
    child_path.write_bytes(b"x")

    child = _create(
        client,
        type_id=606,
        title="第一话",
        parent_id=parent["id"],
        file_path=str(child_path),
    )

    assert child["code"] == "episode_000001"


def test_batch_fill_rejects_illegal_child_type(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=COMIC, file_path=str(parent_dir), title="父资源")
    (parent_dir / "ch1.cbz").write_bytes(b"x")
    child = _create(
        client,
        type_id=COMIC,
        title="第一话",
        parent_id=parent["id"],
        file_path=str(parent_dir / "ch1.cbz"),
    )

    body = client.post("/api/resources/batch", json={"ids": [child["id"]], "type_id": 204}).json()

    assert body["updated"] == []
    assert body["skipped"][0]["id"] == child["id"]
    assert "二级资源的类型" in body["skipped"][0]["reason"]


def test_create_rejects_second_level_type_without_parent(client: TestClient) -> None:
    response = client.post("/api/resources", json={"title": "根级剧集", "type_id": EPISODE})

    assert response.status_code == 400, response.text
    body = response.json()
    assert body["code"] == "invalid_request"
    assert "一级资源类型" in body["message"]


def test_patch_rejects_switching_root_resource_to_second_level_type(client: TestClient) -> None:
    created = _create(client, type_id=COMIC)

    response = client.patch(f"/api/resources/{created['id']}", json={"type_id": EPISODE})

    assert response.status_code == 400, response.text
    assert "一级资源类型" in response.json()["message"]


def test_create_rejects_unknown_author_and_correction(client: TestClient) -> None:
    bad_author = client.post(
        "/api/resources", json={"title": "作者不存在", "type_id": COMIC, "author_id": 9999}
    )
    assert bad_author.status_code == 400, bad_author.text
    assert bad_author.json()["code"] == "invalid_request"
    assert bad_author.json()["message"] == "作者不存在: 9999"

    bad_correction = client.post(
        "/api/resources", json={"title": "修正不存在", "type_id": COMIC, "correction_id": 9999}
    )
    assert bad_correction.status_code == 400, bad_correction.text
    assert bad_correction.json()["message"] == "修正情况不存在: 9999"
    assert client.get("/api/resources").json()["total"] == 0


def test_patch_and_batch_reject_unknown_author(client: TestClient) -> None:
    created = _create(client, type_id=ANIME, title="有作者前")

    patched = client.patch(f"/api/resources/{created['id']}", json={"author_id": 9999})
    assert patched.status_code == 400, patched.text
    assert "作者不存在" in patched.json()["message"]
    assert client.get(f"/api/resources/{created['id']}").json()["author_id"] is None

    batch = client.post("/api/resources/batch", json={"ids": [created["id"]], "author_id": 9999})
    assert batch.status_code == 400, batch.text
    assert "作者不存在" in batch.json()["message"]
    assert client.get(f"/api/resources/{created['id']}").json()["author_id"] is None


def test_cover_returns_image(client: TestClient, tmp_path: Path) -> None:
    image = tmp_path / "封面.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 16)
    created = _create(client, type_id=COMIC, cover_path=str(image))

    response = client.get(f"/api/resources/{created['id']}/cover")

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("image/png")
    assert response.headers["cache-control"] == "no-cache"
    assert response.content == image.read_bytes()


def test_cover_missing_when_not_set(client: TestClient) -> None:
    created = _create(client, type_id=COMIC)

    response = client.get(f"/api/resources/{created['id']}/cover")

    assert response.status_code == 404
    assert response.json()["code"] == "resource_not_found"
    assert response.json()["message"] == "该资源没有封面"


def test_cover_missing_when_file_gone(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, type_id=COMIC, cover_path=str(tmp_path / "gone.png"))

    response = client.get(f"/api/resources/{created['id']}/cover")

    assert response.status_code == 404
    assert "封面文件不存在" in response.json()["message"]


def test_cover_rejects_non_image_suffix(client: TestClient, tmp_path: Path) -> None:
    text_file = tmp_path / "note.txt"
    text_file.write_text("not an image", encoding="utf-8")
    created = _create(client, type_id=COMIC, cover_path=str(text_file))

    response = client.get(f"/api/resources/{created['id']}/cover")

    assert response.status_code == 404
    assert response.json()["code"] == "resource_not_found"


def test_cover_404_for_unknown_resource(client: TestClient) -> None:
    response = client.get("/api/resources/9999/cover")

    assert response.status_code == 404
    assert response.json()["message"] == "资源不存在: 9999"


def test_batch_fill_title_alias_remark(client: TestClient) -> None:
    first = _create(client, type_id=COMIC, title="旧标题一")
    second = _create(client, type_id=COMIC, title="旧标题二")

    response = client.post(
        "/api/resources/batch",
        json={"ids": [first["id"], second["id"]], "title": "统一标题", "alias": "统一别名"},
    )

    assert response.status_code == 200, response.text
    assert sorted(response.json()["updated"]) == sorted([first["id"], second["id"]])
    for resource_id in (first["id"], second["id"]):
        detail = client.get(f"/api/resources/{resource_id}").json()
        assert detail["title"] == "统一标题"
        assert detail["alias"] == "统一别名"
        assert detail["remark"] is None


def test_batch_fill_rejects_empty_title(client: TestClient) -> None:
    created = _create(client, type_id=COMIC, title="保持不变")

    response = client.post("/api/resources/batch", json={"ids": [created["id"]], "title": "  "})

    assert response.status_code == 400, response.text
    assert response.json()["message"] == "标题不能为空"
    assert client.get(f"/api/resources/{created['id']}").json()["title"] == "保持不变"


def test_batch_fill_clears_alias_with_empty_string(client: TestClient) -> None:
    created = _create(client, type_id=COMIC, alias="有别名")

    response = client.post("/api/resources/batch", json={"ids": [created["id"]], "alias": ""})

    assert response.status_code == 200, response.text
    assert client.get(f"/api/resources/{created['id']}").json()["alias"] is None
