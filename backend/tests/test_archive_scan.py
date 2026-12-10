"""归档目录扫描范围：懒加载目录树与任意层级子目录（R-075）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

ARCHIVE_DIR = 401
DATA_DIR = 402


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _configure(client: TestClient, tmp_path: Path) -> Path:
    archive_dir = tmp_path / "archive"
    data_dir = tmp_path / "media"
    archive_dir.mkdir()
    data_dir.mkdir()
    for path, type_id in ((archive_dir, ARCHIVE_DIR), (data_dir, DATA_DIR)):
        response = client.post(
            "/api/configs", json={"path": str(path), "type_id": type_id, "is_main": True}
        )
        assert response.status_code == 201, response.text
    return archive_dir


def test_subdirs_lists_direct_children_for_lazy_tree(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    (archive_dir / "2025冬番" / "第1卷").mkdir(parents=True)
    (archive_dir / "2025冬番" / "cover.jpg").write_text("x", encoding="utf-8")
    (archive_dir / "单部收藏").mkdir()

    body = client.get("/api/archive/subdirs").json()

    assert body["root"] == str(archive_dir)
    assert body["path"] == str(archive_dir)
    items = {item["name"]: item for item in body["items"]}
    assert set(items) == {"2025冬番", "单部收藏"}
    assert items["2025冬番"]["has_subdirs"] is True
    assert items["2025冬番"]["entry_count"] == 2
    assert items["单部收藏"]["has_subdirs"] is False
    assert items["2025冬番"]["path"] == str(archive_dir / "2025冬番")


def test_subdirs_drills_into_nested_directory(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    nested = archive_dir / "2025冬番" / "第1卷"
    (nested / "某动画").mkdir(parents=True)

    body = client.get("/api/archive/subdirs", params={"path": str(nested)}).json()

    assert body["path"] == str(nested)
    assert [item["name"] for item in body["items"]] == ["某动画"]
    assert body["items"][0]["has_subdirs"] is False


def test_subdirs_rejects_path_outside_archive_dir(client: TestClient, tmp_path: Path) -> None:
    _configure(client, tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()

    response = client.get("/api/archive/subdirs", params={"path": str(outside)})

    assert response.status_code == 400
    assert "归档主目录" in response.json()["message"]


def test_subdirs_rejects_relative_path(client: TestClient, tmp_path: Path) -> None:
    _configure(client, tmp_path)

    response = client.get("/api/archive/subdirs", params={"path": "archive/2025冬番"})

    assert response.status_code == 400
    assert "绝对路径" in response.json()["message"]


def test_subdirs_accepts_root_and_file_path_is_rejected(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    (archive_dir / "单部收藏").mkdir()
    file_path = archive_dir / "cover.jpg"
    file_path.write_text("x", encoding="utf-8")

    root_body = client.get("/api/archive/subdirs", params={"path": str(archive_dir)}).json()
    file_response = client.get("/api/archive/subdirs", params={"path": str(file_path)})

    assert [item["name"] for item in root_body["items"]] == ["单部收藏"]
    assert root_body["path"] == str(archive_dir)
    assert file_response.status_code == 400
    assert "目录不存在" in file_response.json()["message"]


def test_subdirs_reports_missing_directory(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    missing = archive_dir / "还没建的目录"

    response = client.get("/api/archive/subdirs", params={"path": str(missing)})

    assert response.status_code == 400
    assert "目录不存在" in response.json()["message"]


def test_subdirs_skips_unreadable_child(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    (archive_dir / "ok").mkdir()
    (archive_dir / "locked").mkdir()
    original = Path.iterdir

    def guarded(path: Path) -> Iterator[Path]:
        if path.name == "locked":
            raise PermissionError("目录被占用")
        return original(path)

    with patch.object(Path, "iterdir", guarded):
        body = client.get("/api/archive/subdirs").json()

    assert [item["name"] for item in body["items"]] == ["ok"]


def test_scan_accepts_nested_subdirectory(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番" / "第1卷"
    scope.mkdir(parents=True)
    (scope / "01.mp4").write_text("a", encoding="utf-8")

    body = client.post("/api/archive/scan", json={"path": str(scope)}).json()

    assert body["scope"] == str(scope)
    assert body["total"] == 1
    assert body["items"][0]["name"] == "01.mp4"


def test_scan_returns_explorer_order_and_titles(client: TestClient, tmp_path: Path) -> None:
    archive_dir = _configure(client, tmp_path)
    scope = archive_dir / "第1卷"
    scope.mkdir()
    (scope / "第10集.mp4").write_text("a", encoding="utf-8")
    (scope / "第2集.mp4").write_text("b", encoding="utf-8")
    (scope / "番外.设定集").mkdir()

    body = client.post("/api/archive/scan", json={"path": str(scope)}).json()

    assert [item["name"] for item in body["items"]] == [
        "番外.设定集",
        "第2集.mp4",
        "第10集.mp4",
    ]
    assert [item["title"] for item in body["items"]] == ["番外.设定集", "第2集", "第10集"]


def test_preflight_endpoint_is_removed(client: TestClient) -> None:
    """归档入口页删除后预检没有消费方，别再顺手加回来（GET 会被 SPA 回退成 200，查路由表）。"""
    schema = client.get("/api/openapi.json").json()

    assert "/api/archive/preflight" not in schema["paths"]
