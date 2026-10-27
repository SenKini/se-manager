"""资源编号：显式编号推进序列、删除不复用、前缀隔离与导入重复拦截（R-001）。"""

from __future__ import annotations

import base64
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.core.xlsx import sheets_bytes
from se_manager.features.resource.application import commands
from se_manager.features.resource.application.errors import CodeConflictError

COMIC = 201
ANIME = 203


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, title: str, **payload: object) -> dict[str, object]:
    body: dict[str, object] = {"title": title, "type_id": COMIC, **payload}
    response = client.post("/api/resources", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


def _import_sheet(client: TestClient, rows: list[list[object]], *, mode: str) -> dict[str, object]:
    content = sheets_bytes((("导入", ["编号", "标题*", "类型"], rows),))
    response = client.post(
        "/api/impexp/import",
        json={
            "kind": "resource",
            "mode": mode,
            "content": base64.b64encode(content).decode("ascii"),
        },
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def test_explicit_code_advances_sequence(client: TestClient) -> None:
    """导入 COMIC_000022 之后自动分配从 23 开始，而不是回到 1。"""
    _import_sheet(client, [["COMIC_000022", "导入的", "漫画"]], mode="incremental")

    created = _create(client, "新增的")

    assert created["code"] == "COMIC_000023"


def test_deleted_serial_is_never_reused(client: TestClient) -> None:
    first = _create(client, "第一条")
    assert client.post("/api/resources/delete", json={"ids": [first["id"]]}).status_code == 200

    second = _create(client, "第二条")

    assert second["code"] != first["code"]
    assert int(str(second["code"]).split("_")[1]) > int(str(first["code"]).split("_")[1])


def test_prefixes_have_independent_sequences(client: TestClient) -> None:
    """编号按资源类型前缀各自推进，互不干扰。"""
    comic = _create(client, "漫画一")
    anime = _create(client, "动画一", type_id=ANIME)

    assert comic["code"] == "COMIC_000001"
    assert anime["code"] == "ANIME_000001"

    comic_next = _create(client, "漫画二")
    assert comic_next["code"] == "COMIC_000002"


def test_incremental_import_rejects_repeated_code(client: TestClient) -> None:
    """增量模式里同一编号出现两行属于坏数据，预检就拦下，不写库。"""
    content = sheets_bytes(
        (
            (
                "导入",
                ["编号", "标题*", "类型"],
                [["COMIC_000010", "甲", "漫画"], ["COMIC_000010", "乙", "漫画"]],
            ),
        )
    )
    payload = {
        "kind": "resource",
        "mode": "incremental",
        "content": base64.b64encode(content).decode("ascii"),
    }

    preview = client.post("/api/impexp/preflight", json=payload)
    assert preview.status_code == 200, preview.text
    assert "编号 COMIC_000010 重复" in str(preview.json()["errors"][0]["message"])

    rejected = client.post("/api/impexp/import", json=payload)
    assert rejected.status_code == 400
    assert client.get("/api/resources").json()["total"] == 0


def test_duplicate_code_surfaces_as_conflict(database: Database) -> None:
    """绕过上层校验直接写同编号时由唯一索引兜底，抛 409 冲突而不是 500。"""
    with database.transaction() as conn:
        commands.create_resource(conn, code="COMIC_000030", title="甲", type_id=COMIC)

    with pytest.raises(CodeConflictError) as excinfo, database.transaction() as conn:
        commands.create_resource(conn, code="COMIC_000030", title="乙", type_id=COMIC)

    assert excinfo.value.status_code == 409
    assert "COMIC_000030" in str(excinfo.value)
