"""三个列表的列头排序：字段白名单、方向与空值置后。"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _resource(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post(
        "/api/resources", json={"title": "排序测试", "type_id": COMIC, **payload}
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def _author(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/authors", json=payload)
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def _download(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/downloads", json={"url": "https://example.com/x", **payload})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_resources_sort_by_title_and_put_empty_dates_last(client: TestClient) -> None:
    _resource(client, title="乙作品", date="2025-01-02")
    _resource(client, title="甲作品", date="2025-01-03")
    _resource(client, title="丙作品")

    by_title = client.get("/api/resources", params={"sort_by": "title", "sort_order": "asc"}).json()
    assert [item["title"] for item in by_title["items"]] == ["丙作品", "乙作品", "甲作品"]

    by_date = client.get("/api/resources", params={"sort_by": "date", "sort_order": "asc"}).json()
    assert [item["title"] for item in by_date["items"]] == ["乙作品", "甲作品", "丙作品"]

    descending = client.get(
        "/api/resources", params={"sort_by": "date", "sort_order": "desc"}
    ).json()
    assert [item["title"] for item in descending["items"]] == ["甲作品", "乙作品", "丙作品"]


def test_resources_sort_by_joined_labels(client: TestClient) -> None:
    author_b = _author(client, name="Beta")
    author_a = _author(client, name="Alpha")
    _resource(client, title="乙", author_id=author_b["id"])
    _resource(client, title="甲", author_id=author_a["id"])

    response = client.get(
        "/api/resources", params={"sort_by": "author", "sort_order": "asc"}
    ).json()
    assert [item["author_name"] for item in response["items"]] == ["Alpha", "Beta"]

    by_type = client.get("/api/resources", params={"sort_by": "type", "sort_order": "asc"}).json()
    assert [item["type_label"] for item in by_type["items"]] == ["漫画", "漫画"]


def test_authors_sort_by_name_deadline_and_status(client: TestClient) -> None:
    _author(client, name="Cara", favorite_status_id=603, deadline="2026-01-01")
    _author(client, name="alice", favorite_status_id=601, deadline="2024-01-01")
    _author(client, name="Bob", favorite_status_id=602)

    by_name = client.get("/api/authors", params={"sort_by": "name", "sort_order": "asc"}).json()
    assert [item["name"] for item in by_name["items"]] == ["alice", "Bob", "Cara"]

    by_deadline = client.get(
        "/api/authors", params={"sort_by": "deadline", "sort_order": "asc"}
    ).json()
    assert [item["name"] for item in by_deadline["items"]] == ["alice", "Cara", "Bob"]

    by_status = client.get(
        "/api/authors", params={"sort_by": "favorite_status", "sort_order": "desc"}
    ).json()
    assert [item["favorite_status_label"] for item in by_status["items"]] == [
        "部分",
        "未知",
        "完全",
    ]


def test_downloads_sort_by_url_author_and_null_date_last(client: TestClient) -> None:
    _download(client, url="https://example.com/c", author="Cara", date="2026-01-03")
    _download(client, url="https://example.com/a", author="alice", date="2026-01-01")
    _download(client, url="https://example.com/b", author="Bob")

    by_url = client.get("/api/downloads", params={"sort_by": "url", "sort_order": "asc"}).json()
    assert [item["url"] for item in by_url["items"]] == [
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/c",
    ]

    by_author = client.get(
        "/api/downloads", params={"sort_by": "author", "sort_order": "desc"}
    ).json()
    assert [item["author"] for item in by_author["items"]] == ["Cara", "Bob", "alice"]

    by_date = client.get("/api/downloads", params={"sort_by": "date", "sort_order": "asc"}).json()
    assert [item["date"] for item in by_date["items"]] == ["2026-01-01", "2026-01-03", None]


@pytest.mark.parametrize(
    ("path", "sort_by"),
    [
        ("/api/resources", "drop_table"),
        ("/api/authors", "password"),
        ("/api/downloads", "remark"),
    ],
)
def test_unknown_sort_field_returns_422(client: TestClient, path: str, sort_by: str) -> None:
    assert client.get(path, params={"sort_by": sort_by}).status_code == 422


@pytest.mark.parametrize(
    ("path", "sort_by"),
    [("/api/resources", "title"), ("/api/authors", "name"), ("/api/downloads", "url")],
)
def test_unknown_sort_order_returns_422(client: TestClient, path: str, sort_by: str) -> None:
    assert (
        client.get(path, params={"sort_by": sort_by, "sort_order": "sideways"}).status_code == 422
    )
