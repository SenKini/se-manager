"""资源扩展值的读写与类型校验（R-018）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201
ANIME = 203


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _field(client: TestClient, *, type_id: int = COMIC, key: str = "pages", **extra: object) -> int:
    payload = {"type_id": type_id, "key": key, "label": "页数", **extra}
    response = client.post("/api/fields", json=payload)
    assert response.status_code == 201, response.text
    field_id: int = response.json()["id"]
    return field_id


def _create(client: TestClient, field_id: int, value: object) -> dict[str, object]:
    response = client.post(
        "/api/resources",
        json={
            "title": "扩展值测试",
            "type_id": COMIC,
            "extras": [{"field_id": field_id, "value": value}],
        },
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_resource_with_extras(client: TestClient) -> None:
    field_id = _field(client, type="number")
    body = _create(client, field_id, "120")
    resource_id = body["id"]

    extras = body["extras"]
    assert isinstance(extras, list)
    assert extras[0]["field_key"] == "pages"
    assert extras[0]["field_label"] == "页数"
    assert extras[0]["value"] == "120"

    detail = client.get(f"/api/resources/{resource_id}").json()
    assert detail["extras"][0]["value"] == "120"


def test_invalid_extra_value_is_rejected(client: TestClient) -> None:
    field_id = _field(client)
    response = client.post(
        "/api/resources",
        json={
            "title": "非法值",
            "type_id": COMIC,
            "extras": [{"field_id": field_id, "value": None}],
        },
    )
    assert response.status_code == 201

    other = _field(client, key="volume", type="number", label="卷数")
    bad = client.post(
        "/api/resources",
        json={
            "title": "非法值",
            "type_id": COMIC,
            "extras": [{"field_id": other, "value": "第一"}],
        },
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "invalid_request"
    assert "不是合法数字" in bad.json()["message"]

    foreign = _field(client, type_id=ANIME, key="studio", label="制作公司")
    rejected = client.post(
        "/api/resources",
        json={
            "title": "越类型",
            "type_id": COMIC,
            "extras": [{"field_id": foreign, "value": "x"}],
        },
    )
    assert rejected.status_code == 400
    assert "没有此扩展字段" in rejected.json()["message"]


def test_update_replaces_extras_and_logs_diff(client: TestClient) -> None:
    field_id = _field(client)
    body = _create(client, field_id, "20")
    resource_id = body["id"]

    updated = client.patch(
        f"/api/resources/{resource_id}", json={"extras": [{"field_id": field_id, "value": "30"}]}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["extras"][0]["value"] == "30"

    cleared = client.patch(f"/api/resources/{resource_id}", json={"extras": []})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["extras"] == []

    logs = client.get("/api/logs", params={"keyword": "扩展字段"}).json()["items"]
    contents = [client.get(f"/api/logs/{item['id']}").json()["content"] for item in logs]
    assert any(
        "扩展字段 页数（pages）: 20" in content and "扩展字段 页数（pages）: 30" in content
        for content in contents
    )
    assert any("扩展字段 页数（pages）: 无" in content for content in contents)


def test_list_includes_extras(client: TestClient) -> None:
    """一级列表要带 extras：前端按分类 tab 展示扩展字段列（R-018）。"""
    field_id = _field(client, key="volume", label="卷数")
    body = _create(client, field_id, "12")

    listing = client.get("/api/resources").json()

    assert listing["total"] == 1
    assert listing["items"][0]["id"] == body["id"]
    assert listing["items"][0]["extras"] == [
        {
            "resource_id": body["id"],
            "field_id": field_id,
            "value": "12",
            "field_key": "volume",
            "field_label": "卷数",
            "field_type": "text",
        }
    ]


def test_children_list_includes_extras(client: TestClient, tmp_path: Path) -> None:
    """二级列表要给回 extras，否则前端编辑弹窗以空值回写会清空扩展字段（回归）。"""
    parent_dir = tmp_path / "动画父目录"
    parent_dir.mkdir()
    parent = client.post(
        "/api/resources",
        json={"title": "动画父", "type_id": ANIME, "file_path": str(parent_dir)},
    ).json()
    child_path = parent_dir / "01.mkv"
    child_path.write_bytes(b"x")
    field_id = _field(client, type_id=ANIME, key="episode_no", label="集号")
    child = client.post(
        "/api/resources",
        json={
            "title": "第一话",
            "type_id": ANIME,
            "parent_id": parent["id"],
            "file_path": str(child_path),
            "extras": [{"field_id": field_id, "value": "E-01"}],
        },
    ).json()

    children = client.get(f"/api/resources/{parent['id']}/children").json()

    assert children["total"] == 1
    extras = children["items"][0]["extras"]
    assert extras == [
        {
            "resource_id": child["id"],
            "field_id": field_id,
            "value": "E-01",
            "field_key": "episode_no",
            "field_label": "集号",
            "field_type": "text",
        }
    ]
