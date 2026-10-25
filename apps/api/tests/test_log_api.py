"""日志写入与查询（T015-T016）。"""

from __future__ import annotations

from collections.abc import Iterator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.features.log.application.queries import SUMMARY_LIMIT
from se_manager.features.log.application.writer import write_log

COMIC = 201


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, title: str = "测试资源") -> dict[str, object]:
    response = client.post("/api/resources", json={"title": title, "type_id": COMIC})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_and_update_append_logs(client: TestClient) -> None:
    created = _create(client)
    assert (
        client.patch(f"/api/resources/{created['id']}", json={"title": "改名"}).status_code == 200
    )

    body = client.get("/api/logs").json()
    assert body["total"] == 2
    latest, first = body["items"]
    assert latest["type"] == "INFO"
    # 列表摘要只取首行（多行日志的标题），完整字段在详情里。
    assert latest["summary"] == "编辑资源：COMIC_000001 改名"
    assert first["summary"] == "新增资源：COMIC_000001 测试资源"

    detail = client.get(f"/api/logs/{latest['id']}").json()
    assert detail["content"].splitlines()[0] == "编辑资源：COMIC_000001 改名"
    assert "执行前：" in detail["content"] and "执行后：" in detail["content"]
    assert "标题: 测试资源" in detail["content"]
    assert "标题: 改名" in detail["content"]


def test_filter_by_level_and_keyword(client: TestClient) -> None:
    _create(client)

    info = client.get("/api/logs", params={"level": "INFO"}).json()
    errors = client.get("/api/logs", params={"level": "ERROR"}).json()
    keyword = client.get("/api/logs", params={"keyword": "新增资源"}).json()

    assert info["total"] == 1
    assert errors["total"] == 0
    assert keyword["total"] == 1


def test_list_truncates_long_content(settings: Settings, database: Database) -> None:
    long_content = "x" * (SUMMARY_LIMIT + 20)
    with database.transaction() as conn:
        write_log(conn, content=long_content)

    with TestClient(create_app(settings)) as client:
        item = client.get("/api/logs").json()["items"][0]

    assert item["summary"].endswith("…")
    assert len(item["summary"]) == SUMMARY_LIMIT + 1


def test_missing_log_returns_404(client: TestClient) -> None:
    response = client.get("/api/logs/999999")
    assert response.status_code == 404
    assert response.json()["code"] == "log_not_found"


def test_export_logs_as_xlsx_and_reject_mutation(client: TestClient) -> None:
    _create(client)
    response = client.get("/api/logs/export", params={"level": "INFO"})
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    workbook = load_workbook(BytesIO(response.content), read_only=True)
    rows = list(workbook["操作日志"].iter_rows(values_only=True))
    assert rows[0] == ("时间", "级别", "内容")
    assert any("新增资源" in str(row[2]) for row in rows[1:])

    assert client.delete("/api/logs/1").status_code == 405
    assert client.put("/api/logs/1", json={}).status_code == 405
