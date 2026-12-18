"""归档自动封面：目录首图、同名图片与显式封面优先。"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from archive_test_support import (
    ANIME,
    COMIC,
    configure_main_dirs,
)


def test_execute_auto_binds_first_image_for_directory_resource(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, data_dir = configure_main_dirs(client, tmp_path)
    folder = archive_dir / "某动画"
    folder.mkdir()
    (folder / "b.jpg").write_bytes(b"b")
    (folder / "a.png").write_bytes(b"a")
    (folder / "note.txt").write_text("not image", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "items": [
                {"path": str(folder), "title": "某动画", "type_id": ANIME}
            ],
        },
    )

    assert response.status_code == 200, response.text
    resource_id = response.json()["items"][0]["resource_id"]
    detail = client.get(f"/api/resources/{resource_id}").json()
    assert detail["cover_path"] == str((data_dir / "ANIME_000001" / "a.png").resolve())
    assert client.get(f"/api/resources/{resource_id}/cover").status_code == 200


def test_execute_auto_binds_same_name_image_for_file_resource(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = configure_main_dirs(client, tmp_path)
    source = archive_dir / "某漫画.cbz"
    source.write_bytes(b"x")
    cover = archive_dir / "某漫画.jpg"
    cover.write_bytes(b"jpg")

    response = client.post(
        "/api/archive/execute",
        json={
            "items": [
                {"path": str(source), "title": "某漫画", "type_id": COMIC}
            ],
        },
    )

    assert response.status_code == 200, response.text
    resource_id = response.json()["items"][0]["resource_id"]
    detail = client.get(f"/api/resources/{resource_id}").json()
    assert detail["cover_path"] == str(cover.resolve())
    assert client.get(f"/api/resources/{resource_id}/cover").status_code == 200


def test_execute_auto_cover_follows_renamed_child_and_keeps_explicit_cover(
    client: TestClient, tmp_path: Path
) -> None:
    """目录首图若是被改名的二级条目，封面路径跟着改名后的落点走。"""
    archive_dir, data_dir = configure_main_dirs(client, tmp_path)
    folder = archive_dir / "某动画"
    folder.mkdir()
    (folder / "01.mp4").write_bytes(b"video")
    cover = folder / "01.jpg"
    cover.write_bytes(b"jpg")

    response = client.post(
        "/api/archive/execute",
        json={
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "children": [{"name": "01.mp4"}, {"name": "01.jpg"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    resource_id = response.json()["items"][0]["resource_id"]
    moved_cover = data_dir / "ANIME_000001" / "episode_000002.jpg"
    assert moved_cover.is_file()
    detail = client.get(f"/api/resources/{resource_id}").json()
    assert detail["cover_path"] == str(moved_cover.resolve())
    children = client.get(f"/api/resources/{resource_id}/children").json()["items"]
    first_child = next(child for child in children if child["code"] == "episode_000001")
    child_detail = client.get(f"/api/resources/{first_child['id']}").json()
    assert child_detail["cover_path"] == str(moved_cover.resolve())


def test_execute_keeps_explicit_cover_even_when_image_exists(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = configure_main_dirs(client, tmp_path)
    folder = archive_dir / "某动画"
    folder.mkdir()
    (folder / "a.png").write_bytes(b"a")

    response = client.post(
        "/api/archive/execute",
        json={
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "cover_path": "D:/covers/a.jpg",
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    resource_id = response.json()["items"][0]["resource_id"]
    detail = client.get(f"/api/resources/{resource_id}").json()
    assert detail["cover_path"] == "D:/covers/a.jpg"
