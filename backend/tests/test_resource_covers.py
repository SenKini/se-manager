"""资源批量分配封面：同目录同名图 / 目录首图两种模式与逐条跳过原因。"""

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
    response = client.post(
        "/api/resources", json={"title": "封面测试", "type_id": COMIC, **payload}
    )
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def _assign(client: TestClient, ids: list[object], mode: str) -> dict[str, object]:
    response = client.post("/api/resources/covers", json={"ids": ids, "mode": mode})
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def _cover_path(client: TestClient, resource_id: object) -> str | None:
    body = client.get(f"/api/resources/{resource_id}").json()
    value = body["cover_path"]
    return None if value is None else str(value)


def test_same_name_picks_first_image_with_same_stem(client: TestClient, tmp_path: Path) -> None:
    comic = tmp_path / "chapter.cbz"
    comic.write_bytes(b"x")
    first = tmp_path / "chapter.jpg"
    first.write_bytes(b"jpg")
    (tmp_path / "chapter.png").write_bytes(b"png")
    (tmp_path / "chapter.txt").write_text("not image", encoding="utf-8")
    created = _create(client, file_path=str(comic))

    body = _assign(client, [created["id"]], "same_name")

    assert body == {"updated": [created["id"]], "skipped": []}
    assert _cover_path(client, created["id"]) == str(first.resolve())


def test_same_name_for_directory_uses_sibling_with_directory_name(
    client: TestClient, tmp_path: Path
) -> None:
    folder = tmp_path / "作品"
    folder.mkdir()
    poster = tmp_path / "作品.webp"
    poster.write_bytes(b"webp")
    created = _create(client, file_path=str(folder))

    body = _assign(client, [created["id"]], "same_name")

    assert body["updated"] == [created["id"]]
    assert _cover_path(client, created["id"]) == str(poster.resolve())


def test_first_in_dir_picks_first_image_inside_directory(
    client: TestClient, tmp_path: Path
) -> None:
    folder = tmp_path / "作品"
    folder.mkdir()
    (folder / "b.jpg").write_bytes(b"b")
    first = folder / "a.png"
    first.write_bytes(b"a")
    (folder / "note.txt").write_text("not image", encoding="utf-8")
    nested = folder / "sub"
    nested.mkdir()
    (nested / "nested.jpg").write_bytes(b"nested")
    created = _create(client, file_path=str(folder))

    body = _assign(client, [created["id"]], "first_in_dir")

    assert body["updated"] == [created["id"]]
    assert _cover_path(client, created["id"]) == str(first.resolve())


def test_first_in_dir_for_file_uses_containing_directory(
    client: TestClient, tmp_path: Path
) -> None:
    folder = tmp_path / "book"
    folder.mkdir()
    (folder / "book.cbz").write_bytes(b"x")
    first = folder / "cover.png"
    first.write_bytes(b"png")
    (folder / "zzz.jpg").write_bytes(b"jpg")
    created = _create(client, file_path=str(folder / "book.cbz"))

    body = _assign(client, [created["id"]], "first_in_dir")

    assert body["updated"] == [created["id"]]
    assert _cover_path(client, created["id"]) == str(first.resolve())


def test_missing_paths_and_images_are_skipped_with_reason(
    client: TestClient, tmp_path: Path
) -> None:
    no_path = _create(client)
    missing = _create(client, file_path=str(tmp_path / "gone.cbz"))
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    empty = _create(client, file_path=str(empty_dir))

    body = _assign(client, [no_path["id"], missing["id"], empty["id"], 9999], "first_in_dir")

    assert body["updated"] == []
    skipped = body["skipped"]
    assert skipped[0] == {"id": no_path["id"], "code": no_path["code"], "reason": "没有文件路径"}
    assert skipped[1]["reason"] == "文件路径不存在"
    assert skipped[2]["reason"] == "目录内没有图片"
    assert skipped[3] == {"id": 9999, "code": "", "reason": "资源不存在"}


def test_assign_writes_summary_log(client: TestClient, tmp_path: Path) -> None:
    comic = tmp_path / "a.cbz"
    comic.write_bytes(b"x")
    (tmp_path / "a.jpg").write_bytes(b"jpg")
    first = _create(client, file_path=str(comic))
    second = _create(client, file_path=str(comic))

    _assign(client, [first["id"], second["id"]], "same_name")

    logs = client.get("/api/logs", params={"keyword": "批量分配封面"}).json()["items"]
    assert logs[0]["summary"] == "批量分配封面：2 条"
    content = client.get(f"/api/logs/{logs[0]['id']}").json()["content"]
    assert "方式: 同目录同名图" in content
    assert "编号: COMIC_000001、COMIC_000002" in content


def test_assign_rejects_unknown_mode_and_empty_ids(client: TestClient) -> None:
    created = _create(client)
    bad_mode = client.post("/api/resources/covers", json={"ids": [created["id"]], "mode": "auto"})
    assert bad_mode.status_code == 422

    empty = client.post("/api/resources/covers", json={"ids": [], "mode": "same_name"})
    assert empty.status_code == 422
