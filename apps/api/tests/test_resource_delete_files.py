"""资源删除：数据目录内的文件同步删除，目录外与未设主目录只删库（迭代第 1 条）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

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
        "/api/resources", json={"title": "待删资源", "type_id": COMIC, **payload}
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_delete_removes_file_inside_data_dir(client: TestClient, tmp_path: Path) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    _main_data_dir(client, data_dir)
    target = data_dir / "COMIC_000001.cbz"
    target.write_text("data", encoding="utf-8")
    resource = _create(client, file_path=str(target))

    response = client.post("/api/resources/delete", json={"ids": [resource["id"]]})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["deleted"] == [resource["id"]]
    assert body["files_deleted"] == [str(target.resolve())]
    assert not target.exists()


def test_delete_removes_directory_tree(client: TestClient, tmp_path: Path) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    _main_data_dir(client, data_dir)
    folder = data_dir / "COMIC_000001"
    folder.mkdir()
    (folder / "01.cbz").write_text("x", encoding="utf-8")
    resource = _create(client, file_path=str(folder))

    body = client.post("/api/resources/delete", json={"ids": [resource["id"]]}).json()

    assert body["files_deleted"] == [str(folder.resolve())]
    assert not folder.exists()


def test_delete_skips_file_outside_data_dir(client: TestClient, tmp_path: Path) -> None:
    data_dir = tmp_path / "media"
    data_dir.mkdir()
    outside = tmp_path / "elsewhere" / "keep.cbz"
    outside.parent.mkdir()
    outside.write_text("keep", encoding="utf-8")
    # 先建资源（此时没有主目录，不搬文件），再配主目录，验证删除时不越界
    resource = _create(client, file_path=str(outside))
    _main_data_dir(client, data_dir)

    body = client.post("/api/resources/delete", json={"ids": [resource["id"]]}).json()

    assert body["deleted"] == [resource["id"]]
    assert body["files_deleted"] == []
    assert body["files_skipped"]
    assert "不在数据目录内" in body["files_skipped"][0]["reason"]
    assert outside.exists()


def test_delete_without_main_dir_keeps_files(client: TestClient, tmp_path: Path) -> None:
    target = tmp_path / "COMIC_000001.cbz"
    target.write_text("data", encoding="utf-8")
    resource = _create(client, file_path=str(target))

    body = client.post("/api/resources/delete", json={"ids": [resource["id"]]}).json()

    assert body["files_deleted"] == []
    assert "主目录" in body["files_skipped"][0]["reason"]
    assert target.exists()
