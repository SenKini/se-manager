"""导入备份：写入失败要给出备份路径，预检失败则不产生备份（R-006 / R-035）。"""

from __future__ import annotations

import base64
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.xlsx import sheets_bytes
from se_manager.features.impexp.application import importing
from se_manager.features.impexp.domain import models


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _sheet(headers: list[str], rows: list[list[object]]) -> bytes:
    return sheets_bytes((("导入", headers, rows),))


def _import(client: TestClient, mode: str, content: bytes) -> Any:
    payload = {
        "kind": "resource",
        "mode": mode,
        "content": base64.b64encode(content).decode("ascii"),
    }
    return client.post("/api/impexp/import", json=payload)


def _backups(settings: Settings) -> list[Path]:
    return sorted(Path(settings.database_path).parent.glob("import_*.db"))


def test_write_failure_returns_existing_backup(
    client: TestClient, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(conn: object, parsed: object) -> dict[str, int]:
        del conn, parsed
        raise models.ImportValidationError("注入的写入失败")

    monkeypatch.setitem(importing._WRITERS, models.KIND_RESOURCE, boom)
    response = _import(client, "overwrite", _sheet(["标题*", "类型"], [["新标题", "漫画"]]))

    assert response.status_code == 400, response.text
    body = response.json()
    assert "写入失败" in body["message"]
    backup = body["details"]["backup"]
    assert Path(backup).is_file()
    assert Path(backup).name.startswith("import_resource_")


def test_preflight_failure_writes_no_backup(client: TestClient, settings: Settings) -> None:
    response = _import(client, "overwrite", _sheet(["标题*", "类型"], [["", "漫画"]]))

    assert response.status_code == 400, response.text
    body = response.json()
    assert not (body.get("details") or {}).get("backup")
    assert _backups(settings) == []


def test_incremental_write_failure_reports_null_backup(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(conn: object, parsed: object) -> dict[str, int]:
        del conn, parsed
        raise models.ImportValidationError("注入的写入失败")

    monkeypatch.setitem(importing._WRITERS, models.KIND_RESOURCE, boom)
    response = _import(client, "incremental", _sheet(["标题*", "类型"], [["新标题", "漫画"]]))

    assert response.status_code == 400, response.text
    assert response.json()["details"]["backup"] is None
