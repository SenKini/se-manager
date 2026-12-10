"""字典树读取、字典项写与删除引用校验（R-039 / R-040 / R-041）。"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

RESOURCE_TYPE_ROOT = 2
COMIC = 201
COMIC_KEY = "COMIC"


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _tree(client: TestClient) -> dict[str, object]:
    response = client.get("/api/dictionaries/tree")
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def _find(nodes: list[dict[str, object]], item_id: int) -> dict[str, object] | None:
    for node in nodes:
        if node["id"] == item_id:
            return node
        found = _find(node["children"], item_id)  # type: ignore[arg-type]
        if found is not None:
            return found
    return None


def test_tree_has_six_roots_and_three_levels(client: TestClient) -> None:
    body = _tree(client)
    assert body["count"] == 6
    roots = body["roots"]
    assert [root["label"] for root in roots] == [
        "下载状态",
        "资源类型",
        "文件类型",
        "目录类型",
        "修正情况",
        "收藏状态",
    ]
    episode = _find(roots, 606)  # type: ignore[arg-type]
    assert episode is not None
    assert episode["depth"] == 3
    assert episode["builtin"] is True
    anime = _find(roots, 203)  # type: ignore[arg-type]
    assert anime is not None
    assert anime["depth"] == 2
    assert [child["id"] for child in anime["children"]] == [606]  # type: ignore[arg-type]
    assert _find(roots, COMIC)["children"] == []  # type: ignore[index]


def test_options_only_return_children_of_root(client: TestClient) -> None:
    response = client.get("/api/dictionaries/options", params={"root_id": RESOURCE_TYPE_ROOT})
    assert response.status_code == 200, response.text
    options = response.json()
    assert [item["id"] for item in options[:5]] == [201, 202, 203, 204, 205]
    assert all(item["depth"] == 2 for item in options)

    assert client.get("/api/dictionaries/options", params={"root_id": 9999}).status_code == 404


def test_create_custom_item_rejects_duplicate_key(client: TestClient) -> None:
    response = client.post(
        "/api/dictionaries/items",
        json={"parent_id": RESOURCE_TYPE_ROOT, "key": "MUSIC", "label": "音乐"},
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["builtin"] is False
    assert _tree(client)["count"] == 6

    duplicate = client.post(
        "/api/dictionaries/items",
        json={"parent_id": RESOURCE_TYPE_ROOT, "key": "MUSIC", "label": "再建一次"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "dict_key_conflict"

    missing_label = client.post(
        "/api/dictionaries/items", json={"parent_id": RESOURCE_TYPE_ROOT, "key": "NOLABEL"}
    )
    assert missing_label.status_code == 422

    fourth = client.post("/api/dictionaries/items", json={"parent_id": 606, "label": "第四级"})
    assert fourth.status_code == 400
    assert fourth.json()["code"] == "dict_invalid"
    assert "最多三级" in fourth.json()["message"]


def test_builtin_item_can_only_change_label(client: TestClient) -> None:
    renamed = client.patch(f"/api/dictionaries/items/{COMIC}", json={"label": "漫画（改）"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["label"] == "漫画（改）"

    rejected = client.patch(f"/api/dictionaries/items/{COMIC}", json={"key": "COMIC2"})
    assert rejected.status_code == 400
    assert rejected.json()["code"] == "dict_item_builtin"

    options = client.get("/api/dictionaries/options", params={"root_id": RESOURCE_TYPE_ROOT}).json()
    assert options[0]["label"] == "漫画（改）"

    logs = client.get("/api/logs").json()
    assert any("编辑字典项" in item["summary"] for item in logs["items"])


def test_batch_delete_skips_referenced_and_builtin(client: TestClient) -> None:
    custom = client.post(
        "/api/dictionaries/items",
        json={"parent_id": RESOURCE_TYPE_ROOT, "key": "MUSIC", "label": "音乐"},
    ).json()
    created = client.post("/api/resources", json={"title": "引用漫画", "type_id": COMIC})
    assert created.status_code == 201, created.text

    response = client.post(
        "/api/dictionaries/items/delete", json={"ids": [custom["id"], COMIC, RESOURCE_TYPE_ROOT]}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["deleted"] == [custom["id"]]
    reasons = {item["id"]: item["reason"] for item in body["skipped"]}
    assert "内置项不可删除" in reasons[COMIC]
    assert reasons[RESOURCE_TYPE_ROOT] == "大类不可删除"

    custom_root = client.post(
        "/api/dictionaries/items",
        json={"parent_id": RESOURCE_TYPE_ROOT, "key": "MUSIC2", "label": "音乐二"},
    ).json()
    client.post("/api/resources", json={"title": "引用自建类型", "type_id": custom_root["id"]})
    blocked = client.post("/api/dictionaries/items/delete", json={"ids": [custom_root["id"]]})
    assert blocked.json()["deleted"] == []
    assert "被资源 1 处" in blocked.json()["skipped"][0]["reason"]


def test_delete_unknown_item_is_skipped(client: TestClient) -> None:
    body = client.post("/api/dictionaries/items/delete", json={"ids": [999999]}).json()
    assert body["deleted"] == []
    assert body["skipped"][0]["reason"] == "字典项不存在"
