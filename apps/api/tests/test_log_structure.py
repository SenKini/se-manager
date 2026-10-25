"""日志统一格式：首行「动作：对象」，明细按「执行前」「执行后」分段。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201
PENDING = 101


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _content(client: TestClient, keyword: str) -> str:
    logs = client.get("/api/logs", params={"keyword": keyword}).json()["items"]
    assert logs, f"没有匹配「{keyword}」的日志"
    detail = client.get(f"/api/logs/{logs[0]['id']}").json()
    return str(detail["content"])


def _create_resource(client: TestClient, title: str = "结构验收") -> dict[str, object]:
    response = client.post("/api/resources", json={"title": title, "type_id": COMIC})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_log_only_has_after_section(client: TestClient) -> None:
    _create_resource(client)
    content = _content(client, "新增资源")
    assert content.splitlines()[0] == "新增资源：COMIC_000001 结构验收"
    assert "执行前：" not in content
    assert "执行后：" in content
    assert "类型: 漫画（COMIC）" in content


def test_update_log_splits_before_and_after(client: TestClient) -> None:
    created = _create_resource(client)
    response = client.patch(f"/api/resources/{created['id']}", json={"title": "改名"})
    assert response.status_code == 200, response.text
    content = _content(client, "编辑资源")
    before, _, after = content.partition("执行后：")
    assert content.splitlines()[0] == "编辑资源：COMIC_000001 改名"
    assert "执行前：" in before
    assert "标题: 结构验收" in before
    assert "标题: 改名" in after


def test_promote_log_records_both_statuses(client: TestClient, tmp_path: Path) -> None:
    target = tmp_path / "download.zip"
    target.write_text("zip", encoding="utf-8")
    created = client.post("/api/downloads", json={"url": "https://example.com/a"})
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["download_status_id"] == PENDING
    patched = client.patch(f"/api/downloads/{record['id']}", json={"path": str(target)})
    assert patched.status_code == 200, patched.text
    promoted = client.post("/api/downloads/promote", json={"ids": [record["id"]]})
    assert promoted.status_code == 200, promoted.text
    content = _content(client, "标记待归档")
    before, _, after = content.partition("执行后：")
    assert content.splitlines()[0] == "标记待归档：1 条"
    assert "状态: 待下载（pending_download）" in before
    assert "状态: 待归档（pending_archive）" in after


def test_delete_author_log_only_has_before_section(client: TestClient) -> None:
    created = client.post("/api/authors", json={"name": "结构验收作者"})
    assert created.status_code == 201, created.text
    author = created.json()
    deleted = client.post("/api/authors/delete", json={"ids": [author["id"]]})
    assert deleted.status_code == 200, deleted.text
    content = _content(client, "删除作者")
    assert content.splitlines()[0] == "删除作者：结构验收作者"
    assert "执行前：" in content
    assert "执行后：" not in content
    assert "一级资源: 0 条" in content
