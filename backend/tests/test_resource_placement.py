"""资源新增搬文件与「打开」操作。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.features.resource.application import opening

COMIC = 201
DATA_DIR = 402


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _main_data_dir(client: TestClient, path: Path) -> None:
    response = client.post(
        "/api/configs", json={"path": str(path), "type_id": DATA_DIR, "is_main": True}
    )
    assert response.status_code == 201, response.text


def _create(client: TestClient, **payload: object) -> dict[str, object]:
    response = client.post(
        "/api/resources", json={"title": "搬运资源", "type_id": COMIC, **payload}
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_create_moves_file_into_data_dir_renamed_by_code(
    client: TestClient, tmp_path: Path
) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    _main_data_dir(client, data_dir)
    source = tmp_path / "inbox" / "作品 第一话.cbz"
    source.parent.mkdir()
    source.write_text("data", encoding="utf-8")

    body = _create(client, file_path=str(source))

    target = data_dir / "COMIC_000001.cbz"
    assert body["file_path"] == str(target.resolve())
    assert target.read_text(encoding="utf-8") == "data"
    assert not source.exists()


def test_create_keeps_file_already_inside_data_dir(client: TestClient, tmp_path: Path) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    _main_data_dir(client, data_dir)
    existing = data_dir / "COMIC_000001.cbz"
    existing.write_text("x", encoding="utf-8")

    body = _create(client, file_path=str(existing))

    assert body["file_path"] == str(existing.resolve())
    assert existing.exists()


def test_create_child_moves_file_into_parent_directory(client: TestClient, tmp_path: Path) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    _main_data_dir(client, data_dir)
    parent_file = tmp_path / "inbox" / "合集"
    parent_file.mkdir(parents=True)
    parent = _create(client, file_path=str(parent_file))
    parent_dir = Path(str(parent["file_path"]))
    child_source = tmp_path / "inbox" / "01.cbz"
    child_source.write_text("c", encoding="utf-8")

    child = _create(client, parent_id=parent["id"], file_path=str(child_source))

    assert Path(str(child["file_path"])) == parent_dir / "01.cbz"
    assert (parent_dir / "01.cbz").exists()
    assert not child_source.exists()


def test_create_without_path_stays_empty(client: TestClient) -> None:
    body = _create(client)
    assert body["file_path"] is None
    assert body["file_type_id"] is None


def test_open_calls_startfile(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "book.zip"
    target.write_text("z", encoding="utf-8")
    body = _create(client, file_path=str(target))
    opened: list[str] = []
    monkeypatch.setattr(opening.os, "startfile", opened.append, raising=False)

    response = client.post(f"/api/resources/{body['id']}/open")

    assert response.status_code == 200, response.text
    assert opened == [str(target.resolve())]


def test_open_directory_uses_explore_verb(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "collection"
    target.mkdir()
    body = _create(client, file_path=str(target))
    calls: list[tuple[str, str | None]] = []

    def record(path: str, verb: str | None = None) -> None:
        calls.append((path, verb))

    monkeypatch.setattr(opening.os, "startfile", record, raising=False)

    response = client.post(f"/api/resources/{body['id']}/open")

    assert response.status_code == 200, response.text
    assert calls == [(str(target.resolve()), "explore")]


def test_open_rejects_missing_file(client: TestClient, tmp_path: Path) -> None:
    body = _create(client, file_path=str(tmp_path / "gone.zip"))

    response = client.post(f"/api/resources/{body['id']}/open")

    assert response.status_code == 400
    assert "文件不存在" in response.json()["message"]


def test_open_rejects_resource_without_path(client: TestClient) -> None:
    body = _create(client)

    response = client.post(f"/api/resources/{body['id']}/open")

    assert response.status_code == 400
    assert "文件路径" in response.json()["message"]
