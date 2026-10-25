"""下载记录 CRUD、筛选、状态单向推进与整批拒绝（R-023 – R-027）。"""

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
PENDING = 101
DOWNLOADED = 102
ARCHIVED = 103


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def database(settings: Settings) -> Database:
    instance = Database(settings.database_path, settings.migrations_dir)
    instance.initialize()
    return instance


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    body = {"url": "https://example.com/a", **payload}
    response = client.post("/api/downloads", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    return result


def _download_file(tmp_path: Path) -> str:
    target = tmp_path / "download.zip"
    target.write_text("zip", encoding="utf-8")
    return str(target)


def test_create_defaults_to_pending_and_writes_log(client: TestClient) -> None:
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
    assert created["download_status_id"] == PENDING
    assert created["status_label"] == "待下载"
    assert created["type_label"] == "漫画"
    logs = client.get("/api/logs").json()["items"]
    assert any(item["summary"] == "新增下载记录：https://example.com/item" for item in logs)


def test_create_rejects_bad_url_type_and_manual_status(client: TestClient) -> None:
    assert client.post("/api/downloads", json={"url": ""}).status_code == 400
    assert client.post("/api/downloads", json={"url": "ftp://x"}).status_code == 400
    bad_type = client.post("/api/downloads", json={"url": "https://x", "type_id": 606})
    assert bad_type.status_code == 400
    # 状态不能由调用方指定：新增一律是 101，推进只走 /downloads/promote。
    archived = client.post(
        "/api/downloads", json={"url": "https://x", "download_status_id": ARCHIVED}
    )
    assert archived.status_code == 422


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
    assert client.get("/api/downloads", params={"status_id": PENDING}).json()["total"] == 3
    assert client.get("/api/downloads/stats").json() == {
        "total": 3,
        "pending": 3,
        "downloaded": 0,
        "archived": 0,
    }


def test_promote_requires_existing_absolute_path(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, url="https://example.com/p")
    record_id = int(str(created["id"]))

    missing_path = client.post("/api/downloads/promote", json={"ids": [record_id]}).json()
    assert missing_path["promoted"] == 0
    assert "必须填写已下载路径" in missing_path["rejected"][0]["reason"]

    client.patch(f"/api/downloads/{record_id}", json={"path": "relative/path.zip"})
    relative = client.post("/api/downloads/promote", json={"ids": [record_id]}).json()
    assert "必须是绝对路径" in relative["rejected"][0]["reason"]

    gone = str(tmp_path / "gone.zip")
    client.patch(f"/api/downloads/{record_id}", json={"path": gone})
    absent = client.post("/api/downloads/promote", json={"ids": [record_id]}).json()
    assert "不存在" in absent["rejected"][0]["reason"]

    client.patch(f"/api/downloads/{record_id}", json={"path": _download_file(tmp_path)})
    promoted = client.post("/api/downloads/promote", json={"ids": [record_id]}).json()
    assert promoted == {"promoted": 1, "rejected": []}
    detail = client.get(f"/api/downloads/{record_id}").json()
    assert detail["download_status_id"] == DOWNLOADED


def test_promote_is_all_or_nothing(client: TestClient, tmp_path: Path) -> None:
    good = _create(client, url="https://example.com/good")
    bad = _create(client, url="https://example.com/bad")
    good_id = int(str(good["id"]))
    bad_id = int(str(bad["id"]))
    client.patch(f"/api/downloads/{good_id}", json={"path": _download_file(tmp_path)})

    result = client.post("/api/downloads/promote", json={"ids": [good_id, bad_id]}).json()
    assert result["promoted"] == 0
    assert [item["id"] for item in result["rejected"]] == [bad_id]
    assert client.get(f"/api/downloads/{good_id}").json()["download_status_id"] == PENDING

    again = client.post("/api/downloads/promote", json={"ids": [good_id]}).json()
    assert again["promoted"] == 1
    repeated = client.post("/api/downloads/promote", json={"ids": [good_id]}).json()
    assert "不能重复推进" in repeated["rejected"][0]["reason"]


def test_status_moves_only_through_operations(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, url="https://example.com/one-way")
    record_id = int(str(created["id"]))
    direct = client.patch(f"/api/downloads/{record_id}", json={"download_status_id": DOWNLOADED})
    assert direct.status_code == 422

    client.patch(f"/api/downloads/{record_id}", json={"path": _download_file(tmp_path)})
    assert client.post("/api/downloads/promote", json={"ids": [record_id]}).json()["promoted"] == 1
    assert client.get(f"/api/downloads/{record_id}").json()["download_status_id"] == DOWNLOADED
    assert (
        client.patch(
            f"/api/downloads/{record_id}", json={"download_status_id": PENDING}
        ).status_code
        == 422
    )


def test_archived_record_is_read_only(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    created = _create(client, url="https://example.com/done", path=_download_file(tmp_path))
    record_id = int(str(created["id"]))
    with database.transaction() as conn:
        conn.execute(
            "UPDATE download_record SET download_status_id = ? WHERE id = ?",
            (ARCHIVED, record_id),
        )
    response = client.patch(f"/api/downloads/{record_id}", json={"path": str(tmp_path / "x.zip")})
    assert response.status_code == 400
    assert "已归档" in response.json()["message"]
    status = client.patch(f"/api/downloads/{record_id}", json={"download_status_id": DOWNLOADED})
    assert status.status_code == 422


def test_delete_keeps_file_and_archivable_pool(client: TestClient, tmp_path: Path) -> None:
    file_path = _download_file(tmp_path)
    created = _create(client, url="https://example.com/keep", path=file_path)
    record_id = int(str(created["id"]))
    assert client.post("/api/downloads/promote", json={"ids": [record_id]}).json()["promoted"] == 1

    pool = client.get("/api/downloads/archivable").json()
    assert pool["total"] == 1
    assert pool["items"][0]["id"] == record_id

    deleted = client.post("/api/downloads/delete", json={"ids": [record_id]}).json()
    assert deleted["deleted"] == [record_id]
    assert Path(file_path).exists()
    assert client.get(f"/api/downloads/{record_id}").status_code == 404


def test_manual_archive_moves_downloaded_to_archived(client: TestClient, tmp_path: Path) -> None:
    target = tmp_path / "done.zip"
    target.write_text("z", encoding="utf-8")
    created = client.post("/api/downloads", json={"url": "https://example.com/a"}).json()
    client.patch(f"/api/downloads/{created['id']}", json={"path": str(target)})
    client.post("/api/downloads/promote", json={"ids": [created["id"]]})

    body = client.post("/api/downloads/archive", json={"ids": [created["id"]]}).json()

    assert body["archived"] == 1
    detail = client.get(f"/api/downloads/{created['id']}").json()
    assert detail["download_status_id"] == 103
    log = client.get("/api/logs", params={"keyword": "标记已归档"}).json()
    assert log["total"] >= 1


def test_manual_archive_rejects_pending_records(client: TestClient) -> None:
    created = client.post("/api/downloads", json={"url": "https://example.com/b"}).json()

    body = client.post("/api/downloads/archive", json={"ids": [created["id"]]}).json()

    assert body["archived"] == 0
    assert body["rejected"][0]["reason"] == "只有「待归档」的记录可以手动标记为已归档"
