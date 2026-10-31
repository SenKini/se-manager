"""二级资源列表（`GET /api/resources/{id}/children`）：与一级列表同口径的筛选、分页与排序。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

COMIC = 201
ANIME = 203
EPISODE = 606


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post("/api/resources", json={"title": "测试资源", **payload})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def _three_episodes(client: TestClient, tmp_path: Path) -> dict[str, object]:
    parent_dir = tmp_path / "动画父目录"
    parent_dir.mkdir()
    parent = _create(client, type_id=ANIME, file_path=str(parent_dir), title="动画父资源")
    for index in range(1, 4):
        episode = parent_dir / f"ep{index}.mkv"
        episode.write_bytes(b"x")
        _create(
            client,
            type_id=EPISODE,
            title=f"第{index}集",
            parent_id=parent["id"],
            file_path=str(episode),
            date=f"2025-01-0{index}",
        )
    return parent


def test_children_list_paginates(client: TestClient, tmp_path: Path) -> None:
    parent = _three_episodes(client, tmp_path)

    first = client.get(f"/api/resources/{parent['id']}/children", params={"size": 2}).json()
    assert first["total"] == 3
    assert first["page"] == 1
    assert first["size"] == 2
    assert [item["date"] for item in first["items"]] == ["2025-01-03", "2025-01-02"]

    second = client.get(
        f"/api/resources/{parent['id']}/children", params={"page": 2, "size": 2}
    ).json()
    assert [item["date"] for item in second["items"]] == ["2025-01-01"]


def test_children_list_filters_by_keyword_and_type(client: TestClient, tmp_path: Path) -> None:
    parent = _three_episodes(client, tmp_path)
    url = f"/api/resources/{parent['id']}/children"

    keyword = client.get(url, params={"keyword": "第2集"}).json()
    assert keyword["total"] == 1
    assert keyword["items"][0]["title"] == "第2集"

    assert client.get(url, params={"type_id": EPISODE}).json()["total"] == 3
    assert client.get(url, params={"type_id": COMIC}).json()["total"] == 0


def test_children_list_sorts_and_404s_for_missing_parent(
    client: TestClient, tmp_path: Path
) -> None:
    parent = _three_episodes(client, tmp_path)
    url = f"/api/resources/{parent['id']}/children"

    by_code = client.get(url, params={"sort_by": "code", "sort_order": "asc"}).json()
    assert [item["title"] for item in by_code["items"]] == ["第1集", "第2集", "第3集"]

    assert client.get("/api/resources/999999/children").status_code == 404
