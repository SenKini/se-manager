"""扩展字段定义 CRUD、类型变更校验与批量删除（R-043 / R-044 / R-045）。"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201
ANIME = 203
GAME = 205
EPISODE = 606
RESOURCE_TYPE_ROOT = 2


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, *, type_id: int = COMIC, key: str = "isbn", **extra: object):
    payload = {"type_id": type_id, "key": key, "label": "ISBN", **extra}
    return client.post("/api/fields", json=payload)


def _seed_resource_with_value(settings: Settings, field_id: int, value: str) -> int:
    """直接写库补一条资源与扩展值（M1 的资源接口还不会写扩展字段）。"""
    from se_manager.core.db import Database

    with Database(settings.database_path, settings.migrations_dir).transaction() as conn:
        cursor = conn.execute(
            "INSERT INTO resource (code, title, type_id) VALUES (?, ?, ?)",
            ("COMIC_999999", "存量资源", COMIC),
        )
        resource_id = int(cursor.lastrowid or 0)
        conn.execute(
            "INSERT INTO resource_extra (resource_id, field_id, value) VALUES (?, ?, ?)",
            (resource_id, field_id, value),
        )
    return resource_id


def test_groups_list_resource_types_with_field_counts(client: TestClient) -> None:
    response = client.get("/api/fields/groups")
    assert response.status_code == 200, response.text
    groups = response.json()
    ids = [group["id"] for group in groups]
    assert COMIC in ids and ANIME in ids and GAME in ids and EPISODE in ids
    counts = {group["id"]: group["field_count"] for group in groups}
    assert counts[GAME] == 1
    assert counts[EPISODE] == 1
    assert RESOURCE_TYPE_ROOT not in ids


def test_create_field_on_type_and_reject_root(client: TestClient) -> None:
    created = _create(client)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["key"] == "isbn"
    assert body["type"] == "text"
    assert body["value_count"] == 0

    on_root = _create(client, type_id=RESOURCE_TYPE_ROOT, key="bad")
    assert on_root.status_code == 400
    assert on_root.json()["code"] == "field_invalid"

    duplicated = _create(client)
    assert duplicated.status_code == 409
    assert duplicated.json()["code"] == "field_key_conflict"


def test_type_change_rejects_unparsable_values(client: TestClient, settings: Settings) -> None:
    created = _create(client, type_id=ANIME, key="spec", label="规格")
    field_id = created.json()["id"]
    _seed_resource_with_value(settings, field_id, "OVA")

    response = client.patch(f"/api/fields/{field_id}", json={"type": "number"})
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "field_type_conflict"
    conflicts = body["details"]["conflicts"]
    assert conflicts[0]["value"] == "OVA"
    assert conflicts[0]["resource_code"] == "COMIC_999999"

    unchanged = client.get("/api/fields", params={"type_id": ANIME}).json()
    assert unchanged[0]["type"] == "text"


def test_delete_field_removes_values(client: TestClient, settings: Settings) -> None:
    created = _create(client, key="region")
    field_id = created.json()["id"]
    _seed_resource_with_value(settings, field_id, "日本")

    deleted = client.post("/api/fields/delete", json={"ids": [field_id]})
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] == [field_id]

    remaining = client.get("/api/fields", params={"type_id": COMIC}).json()
    assert remaining == []

    from se_manager.core.db import Database

    with Database(settings.database_path, settings.migrations_dir).session() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM resource_extra WHERE field_id = ?", (field_id,)
        ).fetchone()
        assert row["total"] == 0
        logs = conn.execute("SELECT content FROM log ORDER BY id DESC LIMIT 1").fetchone()
        assert "删除扩展字段" in logs["content"]


def test_unknown_field_returns_404(client: TestClient) -> None:
    response = client.patch("/api/fields/999999", json={"label": "x"})
    assert response.status_code == 404
    assert response.json()["code"] == "field_not_found"


def test_invalid_field_type_returns_400(client: TestClient) -> None:
    created = _create(client, key="valid_key")
    assert created.status_code == 201, created.text

    for payload in (
        {"type_id": COMIC, "key": "bad_type", "label": "坏类型", "type": "int"},
        {"type_id": COMIC, "key": "bad_type2", "label": "坏类型", "type": "bogus"},
    ):
        response = client.post("/api/fields", json=payload)
        assert response.status_code == 400, response.text
        assert response.json()["code"] == "field_invalid"

    patched = client.patch(f"/api/fields/{created.json()['id']}", json={"type": "bogus"})
    assert patched.status_code == 400, patched.text
    assert patched.json()["code"] == "field_invalid"
    assert client.get("/api/fields", params={"type_id": COMIC}).json()[0]["type"] == "text"


def test_invalid_field_key_returns_400(client: TestClient) -> None:
    response = client.post(
        "/api/fields", json={"type_id": COMIC, "key": "bad key!", "label": "坏键"}
    )

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "field_invalid"
    assert client.get("/api/fields", params={"type_id": COMIC}).json() == []
