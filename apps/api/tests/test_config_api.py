"""目录配置：主目录唯一、路径校验、创建目录与批量删除（R-031 / R-032 / R-033 / R-034）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database

ARCHIVE = 401
RESOURCE = 402
LOG_DIR = 403


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, path: Path, type_id: int = ARCHIVE, is_main: bool = False) -> dict:
    path.mkdir(parents=True, exist_ok=True)
    response = client.post(
        "/api/configs", json={"path": str(path), "type_id": type_id, "is_main": is_main}
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_and_switch_main_directory(client: TestClient, tmp_path: Path) -> None:
    first = _create(client, tmp_path / "archive-a", is_main=True)
    second = _create(client, tmp_path / "archive-b", is_main=True)
    assert second["is_main"] is True
    assert second["type_label"] == "归档"

    listing = client.get("/api/configs", params={"type_id": ARCHIVE}).json()
    mains = [item for item in listing["items"] if item["is_main"]]
    assert [item["id"] for item in mains] == [second["id"]]
    assert client.get(f"/api/configs/{first['id']}").json()["is_main"] is False

    switched = client.post(f"/api/configs/{first['id']}/main")
    assert switched.status_code == 200, switched.text
    assert switched.json()["is_main"] is True
    stats = client.get("/api/configs/stats").json()
    archive = next(item for item in stats if item["type_id"] == ARCHIVE)
    assert archive["total"] == 2
    assert archive["main_total"] == 1


def test_main_dir_missing_and_present(client: TestClient, tmp_path: Path) -> None:
    missing = client.get("/api/configs/main", params={"type_id": ARCHIVE})
    assert missing.status_code == 400
    body = missing.json()
    assert body["code"] == "config_main_missing"
    assert "还没有设置主目录" in body["message"]

    created = _create(client, tmp_path / "archive", is_main=True)
    found = client.get("/api/configs/main", params={"type_id": ARCHIVE})
    assert found.status_code == 200
    assert found.json()["path"] == created["path"]


def test_path_must_be_absolute_existing_and_writable(client: TestClient, tmp_path: Path) -> None:
    relative = client.post("/api/configs", json={"path": "relative/dir", "type_id": ARCHIVE})
    assert relative.status_code == 400
    assert relative.json()["code"] == "config_invalid"

    missing_dir = tmp_path / "not-yet"
    missing = client.post("/api/configs", json={"path": str(missing_dir), "type_id": ARCHIVE})
    assert missing.status_code == 400
    assert missing.json()["code"] == "config_path_missing"

    ensured = client.post("/api/configs/ensure-dir", json={"path": str(missing_dir)})
    assert ensured.status_code == 200, ensured.text
    state = ensured.json()
    assert state["exists"] is True
    assert state["writable"] is True
    assert state["created"] is True

    created = _create(client, missing_dir)
    assert created["path"] == str(missing_dir)


def test_directory_type_must_be_under_config_root(client: TestClient, tmp_path: Path) -> None:
    response = client.post("/api/configs", json={"path": str(tmp_path), "type_id": 201})
    assert response.status_code == 400, response.text
    assert response.json()["code"] == "config_invalid"


def test_batch_delete_skips_main_directory(client: TestClient, tmp_path: Path) -> None:
    main = _create(client, tmp_path / "archive", is_main=True)
    plain = _create(client, tmp_path / "archive-old")

    response = client.post("/api/configs/delete", json={"ids": [main["id"], plain["id"], 99999]})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["deleted"] == [plain["id"]]
    assert body["skipped"][0]["reason"] == "主目录需先切换为普通目录才能删除"
    assert body["skipped"][1] == {"id": 99999, "path": "", "reason": "目录配置不存在"}

    assert client.get(f"/api/configs/{main['id']}").status_code == 200


def test_update_can_demote_and_change_type(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, tmp_path / "archive", is_main=True)
    demoted = client.patch(f"/api/configs/{created['id']}", json={"is_main": False})
    assert demoted.status_code == 200, demoted.text
    assert demoted.json()["is_main"] is False

    log_main = _create(client, tmp_path / "logs", type_id=LOG_DIR, is_main=True)
    promoted = client.patch(
        f"/api/configs/{created['id']}", json={"type_id": LOG_DIR, "is_main": True}
    )
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["type_label"] == "日志"
    assert client.get(f"/api/configs/{log_main['id']}").json()["is_main"] is False

    logs = client.get("/api/logs").json()["items"]
    assert any("编辑目录配置" in item["summary"] for item in logs)


def test_delete_config_directly_verifies_database(
    client: TestClient, tmp_path: Path, database: Database
) -> None:
    created = _create(client, tmp_path / "archive")
    response = client.post("/api/configs/delete", json={"ids": [created["id"]]})
    assert response.json()["deleted"] == [created["id"]]
    with database.session() as conn:
        total = conn.execute("SELECT COUNT(*) AS total FROM config").fetchone()["total"]
    assert total == 0


def test_inspect_dir_reports_absolute_exists_writable(client: TestClient, tmp_path: Path) -> None:
    existing = tmp_path / "archive"
    existing.mkdir()

    ok = client.post("/api/configs/inspect-dir", json={"path": str(existing)})
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["absolute"] is True
    assert body["exists"] is True
    assert body["writable"] is True
    assert body["reason"] == ""

    relative = client.post("/api/configs/inspect-dir", json={"path": "archive"})
    assert relative.json()["absolute"] is False

    missing = client.post("/api/configs/inspect-dir", json={"path": str(tmp_path / "nope")})
    assert missing.json()["exists"] is False
    assert missing.json()["creatable"] is True
    assert missing.json()["reason"] == "目录不存在"


def test_inspect_dir_marks_existing_file(client: TestClient, tmp_path: Path) -> None:
    target = tmp_path / "note.txt"
    target.write_text("x", encoding="utf-8")

    inspected = client.post("/api/configs/inspect-dir", json={"path": str(target)})
    assert inspected.status_code == 200, inspected.text
    state = inspected.json()
    assert state["is_file"] is True
    assert state["exists"] is False
    assert state["creatable"] is False
    assert state["reason"] == "该路径不是目录"


def test_file_path_rejected_without_winerror(client: TestClient, tmp_path: Path) -> None:
    target = tmp_path / "note.txt"
    target.write_text("x", encoding="utf-8")

    saved = client.post("/api/configs", json={"path": str(target), "type_id": ARCHIVE})
    assert saved.status_code == 400, saved.text
    assert "该路径不是目录" in saved.json()["message"]
    assert "WinError" not in saved.text

    ensured = client.post("/api/configs/ensure-dir", json={"path": str(target)})
    assert ensured.status_code == 400, ensured.text
    assert "该路径不是目录" in ensured.json()["message"]
    assert "WinError" not in ensured.text
