"""导入预检的九类坏数据：预检就报行号，且全程不写库（R-005 / R-006）。"""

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

COMIC = 201
ANIME = 203
EPISODE = 606
AV = 204
ARCHIVED = 103
DOWNLOADED = 102


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _sheet(headers: list[str], rows: list[list[object]]) -> bytes:
    return sheets_bytes((("导入", headers, rows),))


def _upload(
    client: TestClient, kind: str, content: bytes, *, mode: str = "incremental"
) -> dict[str, Any]:
    payload = {
        "kind": kind,
        "mode": mode,
        "content": base64.b64encode(content).decode("ascii"),
    }
    response = client.post("/api/impexp/preflight", json=payload)
    assert response.status_code == 200, response.text
    return dict(response.json())


def _counts(database: Database) -> tuple[int, int, int]:
    with database.session() as conn:
        return tuple(  # type: ignore[return-value]
            int(conn.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"])
            for table in ("resource", "download_record", "author")
        )


def _first_error(client: TestClient, kind: str, content: bytes) -> dict[str, Any]:
    preview = _upload(client, kind, content)
    assert preview["errors"], preview
    return dict(preview["errors"][0])


def test_missing_file_path_is_reported(client: TestClient, tmp_path: Path) -> None:
    error = _first_error(
        client,
        "resource",
        _sheet(["标题*", "类型", "文件路径"], [["甲", "漫画", str(tmp_path / "不存在.zip")]]),
    )
    assert error["row"] == 2
    assert "文件路径不存在" in str(error["message"])


def test_unknown_parent_code_is_reported(client: TestClient) -> None:
    error = _first_error(
        client,
        "resource",
        _sheet(["标题*", "类型", "父资源编号"], [["甲", "漫画", "COMIC_999999"]]),
    )
    assert error["row"] == 2
    assert "父资源编号不存在" in str(error["message"])


def test_child_path_outside_parent_is_reported(client: TestClient, tmp_path: Path) -> None:
    parent_dir = tmp_path / "父目录"
    parent_dir.mkdir()
    created = client.post(
        "/api/resources",
        json={"title": "一级", "type_id": ANIME, "file_path": str(parent_dir)},
    )
    assert created.status_code == 201, created.text
    error = _first_error(
        client,
        "resource",
        _sheet(
            ["标题*", "类型", "父资源编号", "文件路径"],
            [["第 1 集", "剧集", created.json()["code"], str(tmp_path / "别处")]],
        ),
    )
    assert error["row"] == 2
    assert "二级资源必须位于一级资源目录内" in str(error["message"])


def test_file_parent_cannot_have_children(client: TestClient, tmp_path: Path) -> None:
    cover = tmp_path / "cover.cbz"
    cover.write_bytes(b"x")
    created = client.post(
        "/api/resources",
        json={"title": "单文件", "type_id": COMIC, "file_path": str(cover)},
    )
    assert created.status_code == 201, created.text
    error = _first_error(
        client,
        "resource",
        _sheet(["标题*", "类型", "父资源编号"], [["二级", "漫画", created.json()["code"]]]),
    )
    assert error["row"] == 2
    assert "单文件资源不能包含二级资源" in str(error["message"])


def test_parent_pointing_to_child_is_reported(client: TestClient) -> None:
    created = client.post("/api/resources", json={"title": "一级", "type_id": ANIME})
    root_id = int(created.json()["id"])
    child = client.post(
        "/api/resources",
        json={"title": "二级", "type_id": EPISODE, "parent_id": root_id},
    )
    assert child.status_code == 201, child.text
    error = _first_error(
        client,
        "resource",
        _sheet(["标题*", "类型", "父资源编号"], [["三级", "剧集", child.json()["code"]]]),
    )
    assert "最多两级，二级资源下不能再挂子级" in str(error["message"])


def test_non_http_url_is_reported(client: TestClient) -> None:
    error = _first_error(
        client,
        "download",
        _sheet(["链接*", "状态"], [["ftp://example.com/a.zip", "待下载"]]),
    )
    assert error["row"] == 2
    assert "http://" in str(error["message"])


def test_too_long_url_is_reported(client: TestClient) -> None:
    long_url = "https://example.com/" + "a" * 2000
    error = _first_error(client, "download", _sheet(["链接*"], [[long_url]]))
    assert "2000" in str(error["message"])


def test_too_long_author_name_is_reported(client: TestClient) -> None:
    error = _first_error(client, "author", _sheet(["名称*"], [["名" * 101]]))
    assert error["row"] == 2
    assert "100" in str(error["message"])


def test_too_long_author_remark_is_reported(client: TestClient) -> None:
    error = _first_error(client, "author", _sheet(["名称*", "备注"], [["甲", "备" * 501]]))
    assert "500" in str(error["message"])


def test_archived_download_record_is_read_only(client: TestClient, tmp_path: Path) -> None:
    downloaded = tmp_path / "a.zip"
    downloaded.write_text("x", encoding="utf-8")
    record = client.post(
        "/api/downloads", json={"url": "https://example.com/a.zip", "path": str(downloaded)}
    )
    assert record.status_code == 201, record.text
    with client.app.state.database.transaction() as conn:  # type: ignore[attr-defined]
        conn.execute(
            "UPDATE download_record SET download_status_id = ? WHERE id = ?",
            (ARCHIVED, record.json()["id"]),
        )
    error = _first_error(
        client,
        "download",
        _sheet(["链接*", "状态"], [["https://example.com/a.zip", "待归档"]]),
    )
    assert error["row"] == 2
    assert "已归档" in str(error["message"])


def test_preflight_keeps_tables_unchanged(client: TestClient, database: Database) -> None:
    before = _counts(database)
    content = _sheet(
        ["标题*", "类型", "文件路径"],
        [["好的行", "漫画", None], ["坏的行", "漫画", "D:/不存在的路径.zip"]],
    )
    _upload(client, "resource", content)
    assert _counts(database) == before
