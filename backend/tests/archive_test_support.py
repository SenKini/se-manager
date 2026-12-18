"""归档测试共用常量与现场准备。"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

ANIME = 203
COMIC = 201
EPISODE = 606
ARCHIVE_DIR = 401
DATA_DIR = 402


def configure_main_dirs(client: TestClient, tmp_path: Path) -> tuple[Path, Path]:
    archive_dir = tmp_path / "archive"
    data_dir = tmp_path / "media"
    archive_dir.mkdir()
    data_dir.mkdir()
    for path, type_id in ((archive_dir, ARCHIVE_DIR), (data_dir, DATA_DIR)):
        response = client.post(
            "/api/configs", json={"path": str(path), "type_id": type_id, "is_main": True}
        )
        assert response.status_code == 201, response.text
    return archive_dir, data_dir


def create_author(client: TestClient, name: str) -> dict[str, object]:
    response = client.post("/api/authors", json={"name": name})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def replace_setup(
    client: TestClient, tmp_path: Path
) -> tuple[Path, Path, dict[str, object], Path]:
    """覆盖归档用的现场：一个已有资源 + 它的数据目录文件。"""
    archive_dir, data_dir = configure_main_dirs(client, tmp_path)
    author = create_author(client, "某作者")
    existing = client.post(
        "/api/resources",
        json={"title": "旧资源", "type_id": ANIME, "author_id": author["id"]},
    ).json()
    old_dir = data_dir / str(existing["code"])
    old_dir.mkdir()
    (old_dir / "01.mp4").write_text("old", encoding="utf-8")
    patched = client.patch(f"/api/resources/{existing['id']}", json={"file_path": str(old_dir)})
    assert patched.status_code == 200, patched.text
    return archive_dir, data_dir, author, old_dir
