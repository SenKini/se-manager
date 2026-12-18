"""归档覆盖模式：自动备份、预检中止与写入失败回滚。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from archive_test_support import (
    ANIME,
    configure_main_dirs,
    create_author,
    replace_setup,
)


def test_replace_mode_drops_existing_resources_of_author(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = configure_main_dirs(client, tmp_path)
    author = create_author(client, "某作者")
    existing = client.post(
        "/api/resources",
        json={"title": "旧资源", "type_id": ANIME, "author_id": author["id"]},
    ).json()
    other = client.post("/api/resources", json={"title": "别人的资源", "type_id": ANIME}).json()
    scope = archive_dir / "新番"
    scope.mkdir()
    (scope / "01.mp4").write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "mode": "replace",
            "items": [
                {
                    "path": str(scope),
                    "title": "新资源",
                    "type_id": ANIME,
                    "author_id": author["id"],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "replace"
    assert body["replaced"] == 1
    assert body["succeeded"] == 1
    assert body["backup"] is not None
    assert Path(str(body["backup"])).is_file()
    assert existing["code"] != other["code"]
    listing = client.get("/api/resources").json()
    titles = {item["title"] for item in listing["items"]}
    assert titles == {"新资源", "别人的资源"}
    assert listing["total"] == 2
    backups = client.get("/api/backups").json()
    assert backups["items"][0]["path"] == body["backup"]


def test_replace_mode_backup_snapshot_keeps_old_resources(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir, author, _old_dir = replace_setup(client, tmp_path)
    scope = archive_dir / "新番"
    scope.mkdir()
    (scope / "01.mp4").write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "mode": "replace",
            "items": [
                {
                    "path": str(scope),
                    "title": "新资源",
                    "type_id": ANIME,
                    "author_id": author["id"],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    backup = Path(str(response.json()["backup"]))
    assert backup.is_file()
    import sqlite3

    connection = sqlite3.connect(backup)
    try:
        titles = {row[0] for row in connection.execute("SELECT title FROM resource")}
    finally:
        connection.close()
    assert "旧资源" in titles
    assert client.get("/api/resources", params={"keyword": "旧资源"}).json()["total"] == 0


def test_replace_mode_requires_author_on_every_item(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = configure_main_dirs(client, tmp_path)
    scope = archive_dir / "新番"
    scope.mkdir()

    response = client.post(
        "/api/archive/execute",
        json={
            "mode": "replace",
            "items": [{"path": str(scope), "title": "新资源", "type_id": ANIME}],
        },
    )

    assert response.status_code == 400
    assert "作者" in response.json()["message"]


def test_replace_aborts_and_keeps_old_data_when_any_item_missing(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir, author, old_dir = replace_setup(client, tmp_path)
    good = archive_dir / "新番"
    good.mkdir()
    (good / "01.mp4").write_text("new", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "mode": "replace",
            "items": [
                {"path": str(good), "title": "新资源", "type_id": ANIME, "author_id": author["id"]},
                {
                    "path": str(archive_dir / "不存在"),
                    "title": "缺失",
                    "type_id": ANIME,
                    "author_id": author["id"],
                },
            ],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["aborted"] is True
    assert (body["succeeded"], body["failed"], body["replaced"]) == (0, 1, 0)
    assert body["backup"] is None
    assert client.get("/api/backups").json()["total"] == 0
    assert "源路径不存在" in body["errors"][0]["reason"]
    listing = client.get("/api/resources", params={"keyword": "旧资源"}).json()
    assert listing["total"] == 1
    assert old_dir.is_dir() and (old_dir / "01.mp4").is_file()
    assert (good / "01.mp4").is_file()


def test_replace_rolls_back_files_and_rows_when_write_fails(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive_dir, _data_dir, author, old_dir = replace_setup(client, tmp_path)
    scopes = []
    for name in ("新番一", "新番二"):
        scope = archive_dir / name
        scope.mkdir()
        (scope / "01.mp4").write_text(name, encoding="utf-8")
        scopes.append(scope)

    from se_manager.features.archive.application import writer
    from se_manager.features.resource.application.errors import ValidationError

    original = writer.create_resource
    calls = {"count": 0}

    def flaky(*args: object, **kwargs: object) -> dict[str, object]:
        calls["count"] += 1
        if calls["count"] == 2:
            raise ValidationError("注入的写入失败")
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(writer, "create_resource", flaky)

    response = client.post(
        "/api/archive/execute",
        json={
            "mode": "replace",
            "items": [
                {
                    "path": str(scope),
                    "title": scope.name,
                    "type_id": ANIME,
                    "author_id": author["id"],
                }
                for scope in scopes
            ],
        },
    )

    assert response.status_code == 400, response.text
    assert "注入的写入失败" in response.json()["message"]
    listing = client.get("/api/resources", params={"keyword": "旧资源"}).json()
    assert listing["total"] == 1
    assert old_dir.is_dir() and (old_dir / "01.mp4").is_file()
    for scope in scopes:
        assert (scope / "01.mp4").is_file()
