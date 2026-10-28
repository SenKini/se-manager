"""归档预检：源缺失 / 目标不可写 / 同名冲突 / 类型越级四类明细，且不动库与磁盘（R-004）。"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.features.archive.application import precheck
from se_manager.features.archive.domain import models

ANIME = 203
COMIC = 201
ARCHIVE_DIR = 401
DATA_DIR = 402


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _configure(client: TestClient, tmp_path: Path) -> tuple[Path, Path]:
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


def _item(path: Path | None, **payload: object) -> models.ArchiveItemInput:
    return models.ArchiveItemInput.from_mapping(
        {"path": None if path is None else str(path), **payload}
    )


def _snapshot(database: Database, data_dir: Path) -> tuple[int, list[str]]:
    with database.session() as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM resource").fetchone()[0])
    files = sorted(str(path.relative_to(data_dir)) for path in data_dir.rglob("*"))
    return total, files


def _check(
    database: Database, items: list[models.ArchiveItemInput], data_dir: Path, archive_dir: Path
) -> precheck.Report:
    with database.session() as conn:
        return precheck.check_items(
            conn, source=models.SOURCE_SCAN, items=items, data_dir=data_dir, archive_dir=archive_dir
        )


def test_check_items_reports_missing_source_only(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    (archive_dir / "有货").mkdir()
    before = _snapshot(database, data_dir)

    report = _check(
        database,
        [_item(archive_dir / "有货", title="有货"), _item(archive_dir / "没货", title="没货")],
        data_dir,
        archive_dir,
    )

    assert report.ok is False
    assert [issue.index for issue in report.failed] == [1]
    assert "源路径不存在" in str(report.failed[0].reason)
    assert _snapshot(database, data_dir) == before


def test_check_items_reports_unwritable_target(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    (archive_dir / "有货").mkdir()
    data_dir.rmdir()
    before = _snapshot(database, data_dir)

    report = _check(database, [_item(archive_dir / "有货", title="有货")], data_dir, archive_dir)

    assert "目标目录不存在" in str(report.failed[0].reason)
    assert _snapshot(database, data_dir) == before


def test_check_items_reports_name_conflict(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    source = archive_dir / "有货"
    source.mkdir()
    (data_dir / "ANIME_000001").write_text("已被占用", encoding="utf-8")
    before = _snapshot(database, data_dir)

    report = _check(database, [_item(source, title="有货", type_id=ANIME)], data_dir, archive_dir)

    assert "同名" in str(report.failed[0].reason)
    assert _snapshot(database, data_dir) == before


def test_check_items_rejects_second_level_type_for_root(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    (archive_dir / "有货").mkdir()

    report = _check(
        database, [_item(archive_dir / "有货", title="有货", type_id=606)], data_dir, archive_dir
    )

    assert "一级资源只能使用一级资源类型" in str(report.failed[0].reason)


def test_check_items_rejects_children_under_single_file(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    source = archive_dir / "单文件.cbz"
    source.write_text("x", encoding="utf-8")
    before = _snapshot(database, data_dir)

    report = _check(
        database,
        [_item(source, title="单文件", type_id=COMIC, children=[{"name": "里面的"}])],
        data_dir,
        archive_dir,
    )

    assert report.ok is False
    assert "单文件一级资源不能包含二级条目" in str(report.failed[0].reason)
    assert _snapshot(database, data_dir) == before


def test_check_replace_counts_resources_and_files(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    _archive_dir, data_dir = _configure(client, tmp_path)
    author = client.post("/api/authors", json={"name": "某作者"}).json()
    folder = data_dir / "old"
    folder.mkdir()
    created = client.post(
        "/api/resources",
        json={"title": "旧资源", "type_id": ANIME, "author_id": author["id"]},
    ).json()
    client.patch(f"/api/resources/{created['id']}", json={"file_path": str(folder)})
    item = _item(Path("x"), title="新资源", type_id=ANIME, author_id=author["id"])

    with database.session() as conn:
        preview = precheck.check_replace(conn, [item])

    assert preview.authors == ("某作者",)
    assert (preview.resources, preview.children, preview.files) == (1, 0, 1)
    assert preview.to_dict()["files"] == 1


def test_check_items_accepts_writable_target(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    source = archive_dir / "有货"
    source.mkdir()
    (source / "01.mp4").write_text("a", encoding="utf-8")
    before = _snapshot(database, data_dir)

    report = _check(database, [_item(source, title="有货", type_id=ANIME)], data_dir, archive_dir)

    assert report.ok is True
    assert report.items[0].resolved is not None
    assert os.path.samefile(report.items[0].resolved.source, source)
    assert _snapshot(database, data_dir) == before


def test_precheck_endpoint_reports_issues_and_replace_impact(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    author = client.post("/api/authors", json={"name": "某作者"}).json()
    folder = data_dir / "old"
    folder.mkdir()
    created = client.post(
        "/api/resources", json={"title": "旧资源", "type_id": ANIME, "author_id": author["id"]}
    ).json()
    client.patch(f"/api/resources/{created['id']}", json={"file_path": str(folder)})
    good = archive_dir / "新番"
    good.mkdir()
    (good / "01.mp4").write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/precheck",
        json={
            "source": "scan",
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
    assert body["ok"] is False
    assert body["issues"][0]["index"] == 1
    assert body["replace"]["resources"] == 1
    assert body["replace"]["files"] == 1
