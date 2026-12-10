"""下载记录 CRUD、筛选与「未下载 / 已下载」批量标记（R-023 – R-027）。"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201
ANIME = 203
UNDOWNLOADED = 101
DOWNLOADED = 102


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    body = {"url": "https://example.com/a", **payload}
    response = client.post("/api/downloads", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    return result


def _mark(client: TestClient, ids: list[int], status_id: int) -> dict[str, object]:
    response = client.post("/api/downloads/status", json={"ids": ids, "status_id": status_id})
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_defaults_to_undownloaded_and_writes_log(client: TestClient) -> None:
    created = _create(
        client,
        url="  https://example.com/item  ",
        author="  某某  ",
        type_id=COMIC,
        date="2026-01-31",
        unzip_code="abcd",
        extraction_code="1234",
        remark="备注",
    )
    assert created["url"] == "https://example.com/item"
    assert created["author"] == "某某"
    assert created["download_status_id"] == UNDOWNLOADED
    assert created["status_label"] == "未下载"
    assert created["type_label"] == "漫画"
    assert "path" not in created
    logs = client.get("/api/logs").json()["items"]
    assert any(item["summary"] == "新增下载记录：https://example.com/item" for item in logs)


def test_create_rejects_bad_url_type_and_manual_status(client: TestClient) -> None:
    assert client.post("/api/downloads", json={"url": ""}).status_code == 400
    assert client.post("/api/downloads", json={"url": "ftp://x"}).status_code == 400
    bad_type = client.post("/api/downloads", json={"url": "https://x", "type_id": 606})
    assert bad_type.status_code == 400
    # 状态与路径都不再由调用方指定：新增一律是 101，标记只走 /downloads/status。
    assert (
        client.post(
            "/api/downloads", json={"url": "https://x", "download_status_id": DOWNLOADED}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/downloads", json={"url": "https://x", "path": "D:/a.zip"}).status_code
        == 422
    )


def test_list_filters_and_stats(client: TestClient) -> None:
    _create(client, url="https://example.com/comic", author="甲", type_id=COMIC, date="2026-01-01")
    _create(client, url="https://example.com/anime", author="乙", type_id=ANIME, date="2026-02-01")
    _create(client, url="https://example.com/other", author="丁", type_id=ANIME, date="2026-03-01")

    keyword = client.get("/api/downloads", params={"keyword": "乙"}).json()
    assert keyword["total"] == 1
    assert keyword["items"][0]["url"] == "https://example.com/anime"

    by_type = client.get("/api/downloads", params={"type_id": ANIME}).json()
    assert by_type["total"] == 2

    by_date = client.get(
        "/api/downloads", params={"date_from": "2026-02-01", "date_to": "2026-02-28"}
    ).json()
    assert by_date["total"] == 1
    assert client.get("/api/downloads", params={"status_id": UNDOWNLOADED}).json()["total"] == 3
    assert client.get("/api/downloads/stats").json() == {
        "total": 3,
        "undownloaded": 3,
        "downloaded": 0,
    }


def test_status_marks_both_ways(client: TestClient) -> None:
    first = _create(client, url="https://example.com/one")
    second = _create(client, url="https://example.com/two")
    ids = [int(str(first["id"])), int(str(second["id"]))]

    assert _mark(client, ids, DOWNLOADED) == {"updated": 2, "rejected": []}
    assert client.get(f"/api/downloads/{ids[0]}").json()["download_status_id"] == DOWNLOADED
    stats = client.get("/api/downloads/stats").json()
    assert stats == {"total": 2, "undownloaded": 0, "downloaded": 2}

    # 只有两态，误标一条可以直接标回来。
    assert _mark(client, [ids[0]], UNDOWNLOADED) == {"updated": 1, "rejected": []}
    assert client.get(f"/api/downloads/{ids[0]}").json()["download_status_id"] == UNDOWNLOADED
    # 已在目标状态的记录按无需变更处理，不报错也不重复写日志。
    assert _mark(client, [ids[0]], UNDOWNLOADED) == {"updated": 0, "rejected": []}

    logs = client.get("/api/logs", params={"keyword": "标记已下载"}).json()
    assert logs["total"] >= 1


def test_status_is_all_or_nothing_on_missing_ids(client: TestClient) -> None:
    created = _create(client, url="https://example.com/good")
    record_id = int(str(created["id"]))

    result = _mark(client, [record_id, 9999], DOWNLOADED)

    assert result["updated"] == 0
    assert [item["id"] for item in result["rejected"]] == [9999]
    assert result["rejected"][0]["reason"] == "下载记录不存在"
    assert client.get(f"/api/downloads/{record_id}").json()["download_status_id"] == UNDOWNLOADED


def test_status_rejects_archived_id(client: TestClient) -> None:
    created = _create(client, url="https://example.com/old")
    response = client.post("/api/downloads/status", json={"ids": [created["id"]], "status_id": 103})

    assert response.status_code == 400
    assert "下载状态" in response.json()["message"]
    assert client.get(f"/api/downloads/{created['id']}").json()["download_status_id"] == 101


def test_edit_cannot_touch_status_or_path(client: TestClient) -> None:
    created = _create(client, url="https://example.com/edit")
    record_id = int(str(created["id"]))

    status = client.patch(f"/api/downloads/{record_id}", json={"download_status_id": DOWNLOADED})
    assert status.status_code == 422
    path = client.patch(f"/api/downloads/{record_id}", json={"path": "D:/a.zip"})
    assert path.status_code == 422

    edited = client.patch(f"/api/downloads/{record_id}", json={"author": "甲", "remark": "备注"})
    assert edited.status_code == 200
    assert edited.json()["author"] == "甲"
    assert edited.json()["download_status_id"] == UNDOWNLOADED
    logs = client.get("/api/logs", params={"keyword": "编辑下载记录"}).json()
    assert logs["total"] >= 1


def test_delete_removes_record_and_writes_log(client: TestClient) -> None:
    created = _create(client, url="https://example.com/keep")
    record_id = int(str(created["id"]))
    _mark(client, [record_id], DOWNLOADED)

    deleted = client.post("/api/downloads/delete", json={"ids": [record_id]}).json()

    assert deleted == {"deleted": [record_id], "skipped": []}
    assert client.get(f"/api/downloads/{record_id}").status_code == 404
    logs = client.get("/api/logs", params={"keyword": "删除下载记录"}).json()
    assert logs["total"] >= 1
