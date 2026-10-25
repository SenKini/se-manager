"""资源 API（T008）：新增、校验、列表、编号与文件类型自动维护。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/resources", json={"title": "测试资源", **payload})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_resource_allocates_code(client: TestClient) -> None:
    body = _create(client, type_id=COMIC)
    assert body["code"] == "COMIC_000001"
    assert body["title"] == "测试资源"
    assert body["type_label"] == "漫画"
    assert body["file_type_id"] is None

    second = _create(client, type_id=COMIC)
    assert second["code"] == "COMIC_000002"


def test_create_requires_title(client: TestClient) -> None:
    response = client.post("/api/resources", json={"title": "  ", "type_id": COMIC})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_create_rejects_unknown_type(client: TestClient) -> None:
    response = client.post("/api/resources", json={"title": "x", "type_id": 9999})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_create_detects_directory_and_file(client: TestClient, tmp_path: Path) -> None:
    folder = tmp_path / "作品"
    folder.mkdir()
    directory = _create(client, type_id=COMIC, file_path=str(folder))
    file_body = _create(client, type_id=COMIC, file_path=str(tmp_path / "cover.jpg"))

    assert directory["file_type_id"] == 302
    assert directory["file_path"] == str(folder.resolve())
    assert file_body["file_type_id"] == 301


def test_list_filters_by_type_and_keyword(client: TestClient) -> None:
    _create(client, type_id=COMIC, title="漫画甲")
    _create(client, type_id=204, title="影片乙")

    all_items = client.get("/api/resources").json()
    comics = client.get("/api/resources", params={"type_id": COMIC}).json()
    keyword = client.get("/api/resources", params={"keyword": "影片"}).json()

    assert all_items["total"] == 2
    assert comics["total"] == 1
    assert comics["items"][0]["code"] == "COMIC_000001"
    assert keyword["total"] == 1
    assert keyword["items"][0]["type_key"] == "AV"


def test_get_detail_returns_404_for_missing(client: TestClient) -> None:
    response = client.get("/api/resources/123456")
    assert response.status_code == 404
    assert response.json()["code"] == "resource_not_found"


def test_patch_updates_title_and_path(client: TestClient, tmp_path: Path) -> None:
    created = _create(client, type_id=COMIC)
    folder = tmp_path / "目录"
    folder.mkdir()

    response = client.patch(
        f"/api/resources/{created['id']}",
        json={"title": "改名后", "file_path": str(folder)},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "改名后"
    assert body["code"] == created["code"]
    assert body["file_type_id"] == 302


def test_patch_missing_resource_returns_404(client: TestClient) -> None:
    response = client.patch("/api/resources/9999", json={"title": "x"})
    assert response.status_code == 404


def test_type_and_field_options(client: TestClient) -> None:
    types = client.get("/api/resources/types").json()
    fields = client.get("/api/resources/field-definitions", params={"type_id": 204}).json()

    assert [item["id"] for item in types] == [201, 202, 203, 204, 205]
    assert [item["key"] for item in fields] == ["actor", "code"]
