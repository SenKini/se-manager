"""导入总闸：三类对象各一行好数据 + 一行坏数据，预检报行号、导入不落库也不备份（R-006）。"""

from __future__ import annotations

import base64
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.core.xlsx import sheets_bytes

TABLES = ("resource", "download_record", "author")
KIND_TABLE = {"resource": "resource", "download": "download_record", "author": "author"}


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _sheet(headers: list[str], rows: list[list[object]]) -> bytes:
    return sheets_bytes((("导入", headers, rows),))


BAD_ROWS: dict[str, tuple[list[str], list[list[object]], str]] = {
    "resource": (
        ["标题*", "类型", "文件路径"],
        [["好资源", "漫画", None], ["坏资源", "漫画", "D:/不存在的路径.zip"]],
        "文件路径不存在",
    ),
    "download": (
        ["链接*"],
        [["https://example.com/ok.zip"], ["ftp://example.com/bad.zip"]],
        "http://",
    ),
    "author": (
        ["名称*"],
        [["好作者"], ["名" * 101]],
        "100",
    ),
}


def _post(client: TestClient, action: str, kind: str, content: bytes) -> Any:
    payload = {
        "kind": kind,
        "mode": "overwrite",
        "content": base64.b64encode(content).decode("ascii"),
    }
    return client.post(f"/api/impexp/{action}", json=payload)


def _counts(database: Database) -> dict[str, int]:
    with database.session() as conn:
        return {
            table: int(conn.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"])
            for table in TABLES
        }


def _backups(settings: Settings) -> list[str]:
    return sorted(path.name for path in Path(settings.database_path).parent.glob("import_*.db"))


@pytest.mark.parametrize("kind", sorted(BAD_ROWS))
def test_bad_row_is_reported_and_blocks_whole_import(
    client: TestClient, database: Database, settings: Settings, kind: str
) -> None:
    headers, rows, keyword = BAD_ROWS[kind]
    content = _sheet(headers, rows)
    before_counts = _counts(database)
    before_backups = _backups(settings)

    preview = _post(client, "preflight", kind, content)
    assert preview.status_code == 200, preview.text
    errors = preview.json()["errors"]
    assert len(errors) == 1
    assert errors[0]["row"] == 3
    assert keyword in str(errors[0]["message"])

    imported = _post(client, "import", kind, content)
    assert imported.status_code == 400, imported.text
    assert imported.json()["code"] == "import_invalid"
    assert _counts(database) == before_counts
    assert _backups(settings) == before_backups


@pytest.mark.parametrize("kind", sorted(BAD_ROWS))
def test_good_rows_are_accepted(client: TestClient, database: Database, kind: str) -> None:
    headers, rows, _keyword = BAD_ROWS[kind]
    preview = _post(client, "preflight", kind, _sheet(headers, rows[:1]))

    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["errors"] == []
    assert body["valid"] == 1
    assert _counts(database)[KIND_TABLE[kind]] == 0
