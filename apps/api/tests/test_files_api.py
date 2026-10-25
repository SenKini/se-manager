"""本地文件选择端点（/api/files/pick）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.api import files as files_api
from se_manager.core.config import Settings
from se_manager.core.filedialog import FileDialogUnavailable, build_filter


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_pick_returns_selected_path(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    chosen = tmp_path / "cover.png"
    monkeypatch.setattr(files_api, "pick_file", lambda **_kwargs: chosen)

    response = client.post("/api/files/pick", json={"filter_pattern": "*.png"})

    assert response.status_code == 200, response.text
    assert response.json() == {"path": str(chosen)}


def test_pick_returns_null_when_cancelled(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(files_api, "pick_file", lambda **_kwargs: None)

    response = client.post("/api/files/pick", json={})

    assert response.status_code == 200
    assert response.json() == {"path": None}


def test_pick_maps_unavailable_dialog_to_501(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(**_kwargs: object) -> None:
        raise FileDialogUnavailable("当前平台不支持原生文件选择对话框")

    monkeypatch.setattr(files_api, "pick_file", boom)

    response = client.post("/api/files/pick", json={})

    assert response.status_code == 501
    body = response.json()
    assert body["code"] == "file_dialog_unavailable"
    assert "不支持" in body["message"]


def test_pick_rejects_unsafe_filter_pattern(client: TestClient) -> None:
    response = client.post("/api/files/pick", json={"filter_pattern": "*.png\0evil"})

    assert response.status_code == 422


def test_build_filter_uses_double_null_terminators() -> None:
    assert build_filter("图片", "*.png;*.jpg") == "图片 (*.png;*.jpg)\0*.png;*.jpg\0\0"


def test_pick_dir_returns_selected_directory(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    chosen = tmp_path / "archive"
    monkeypatch.setattr(files_api, "pick_directory", lambda **_kwargs: chosen)

    response = client.post("/api/files/pick-dir", json={"title": "选择归档目录"})

    assert response.status_code == 200, response.text
    assert response.json() == {"path": str(chosen)}


def test_pick_dir_cancel_and_unavailable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(files_api, "pick_directory", lambda **_kwargs: None)
    assert client.post("/api/files/pick-dir", json={}).json() == {"path": None}

    def boom(**_kwargs: object) -> None:
        raise FileDialogUnavailable("当前平台不支持原生目录选择对话框")

    monkeypatch.setattr(files_api, "pick_directory", boom)
    response = client.post("/api/files/pick-dir", json={})
    assert response.status_code == 501
    assert response.json()["code"] == "file_dialog_unavailable"
