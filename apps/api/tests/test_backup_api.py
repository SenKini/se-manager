"""数据库主动备份（迭代第 3 条）：VACUUM INTO 到备份目录并列表展示。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_create_backup_writes_file_and_lists(client: TestClient) -> None:
    response = client.post("/api/backups")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["name"].startswith("se-manager_")
    assert body["name"].endswith(".db")
    assert Path(body["path"]).is_file()
    assert body["size_bytes"] > 0

    listing = client.get("/api/backups").json()
    assert listing["total"] == 1
    assert listing["items"][0]["name"] == body["name"]
    assert listing["dir"] == str(Path(body["path"]).parent)


def test_backups_get_distinct_names(client: TestClient) -> None:
    first = client.post("/api/backups").json()
    second = client.post("/api/backups").json()

    assert first["name"] != second["name"]
    assert client.get("/api/backups").json()["total"] == 2


def test_backup_writes_log(client: TestClient) -> None:
    client.post("/api/backups")

    logs = client.get("/api/logs").json()["items"]
    assert any(item["summary"].startswith("备份数据库：") for item in logs)
