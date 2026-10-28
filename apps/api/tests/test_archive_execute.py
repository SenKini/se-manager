"""归档执行：下载与扫描两种来源、二级继承、失败逐条回滚（R-001 – R-013）。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings

ANIME = 203
COMIC = 201
EPISODE = 606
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


def _download(client: TestClient, path: Path, **extra: object) -> dict[str, object]:
    body = {"url": "https://example.com/item", "path": str(path), "type_id": COMIC, **extra}
    response = client.post("/api/downloads", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    promoted = client.post("/api/downloads/promote", json={"ids": [result["id"]]})
    assert promoted.json()["promoted"] == 1, promoted.text
    detail = client.get(f"/api/downloads/{result['id']}").json()
    assert detail["download_status_id"] == 102
    return result


def test_preflight_reports_missing_main_dirs(client: TestClient) -> None:
    body = client.get("/api/archive/preflight").json()

    assert body["archive_dir"] is None
    assert body["data_dir"] is None
    assert "主目录" in body["blocked_reason"]
    assert body["archivable_downloads"] == 0


def test_preflight_counts_downloads_and_subdirs(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    (archive_dir / "2025冬番").mkdir()
    (archive_dir / "单部收藏").mkdir()
    downloaded = tmp_path / "a.zip"
    downloaded.write_text("zip", encoding="utf-8")
    _download(client, downloaded)

    body = client.get("/api/archive/preflight").json()

    assert body["archivable_downloads"] == 1
    assert body["archive_subdirs"] == 2
    assert body["blocked_reason"] is None


def test_preflight_survives_missing_archive_directory(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    archive_dir.rmdir()

    response = client.get("/api/archive/preflight")

    assert response.status_code == 200
    body = response.json()
    assert body["archive_subdirs"] == 0
    assert "归档主目录不存在" in body["blocked_reason"]


def test_scan_rejects_scope_outside_archive_main_dir(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    (archive_dir / "2025冬番").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    response = client.post("/api/archive/scan", json={"path": str(outside)})

    assert response.status_code == 400
    assert "归档主目录" in response.json()["message"]


def test_scan_lists_scope_items_with_children(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番"
    (scope / "某动画").mkdir(parents=True)
    (scope / "某动画" / "01.mp4").write_text("a", encoding="utf-8")
    (scope / "单集.mp4").write_text("b", encoding="utf-8")

    body = client.post("/api/archive/scan", json={"path": str(scope)}).json()

    assert body["total"] == 2
    folder = next(item for item in body["items"] if item["is_dir"])
    assert [child["name"] for child in folder["children"]] == ["01.mp4"]


def test_download_children_are_listed_for_directory_source(
    client: TestClient, tmp_path: Path
) -> None:
    """已下载路径是目录时，接口把直接条目带出来，且只扫一层（R-015 / R-036）。"""
    _archive_dir, _data_dir = _configure(client, tmp_path)
    folder = tmp_path / "downloads" / "某动画"
    folder.mkdir(parents=True)
    (folder / "01.mp4").write_text("a", encoding="utf-8")
    (folder / "子目录").mkdir()
    (folder / "子目录" / "更深层.mp4").write_text("x", encoding="utf-8")
    _download(client, folder)

    body = client.get("/api/archive/downloads").json()

    item = next(row for row in body["items"] if str(row["path"]) == str(folder))
    assert item["is_dir"] is True
    assert [child["name"] for child in item["children"]] == ["子目录", "01.mp4"]
    assert next(child for child in item["children"] if child["is_dir"])["children"] == []


def test_download_children_absent_for_file_source(client: TestClient, tmp_path: Path) -> None:
    _archive_dir, _data_dir = _configure(client, tmp_path)
    single = tmp_path / "downloads" / "单文件.cbz"
    single.parent.mkdir()
    single.write_text("z", encoding="utf-8")
    _download(client, single)

    body = client.get("/api/archive/downloads").json()

    item = next(row for row in body["items"] if str(row["path"]) == str(single))
    assert item["is_dir"] is False
    assert item["children"] == []


def test_download_children_execute_creates_level1(client: TestClient, tmp_path: Path) -> None:
    """下载来源是目录时，勾选的子条目真会变成 level=1 资源，且仍留在父目录内（R-015 / R-036）。"""
    _archive_dir, data_dir = _configure(client, tmp_path)
    folder = tmp_path / "downloads" / "某动画"
    folder.mkdir(parents=True)
    for name in ("01.mp4", "02.mp4", "03.mp4"):
        (folder / name).write_text("a", encoding="utf-8")
    record = _download(client, folder, type_id=ANIME)

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "download",
            "items": [
                {
                    "download_id": record["id"],
                    "title": "某动画",
                    "type_id": ANIME,
                    "children": [{"name": "01.mp4", "alias": "第一集"}, {"name": "02.mp4"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["succeeded"] == 1
    assert body["failed"] == 0
    resource_id = body["items"][0]["resource_id"]
    children = client.get(f"/api/resources/{resource_id}/children").json()
    assert children["total"] == 2
    assert {child["level"] for child in children["items"]} == {1}
    # 勾选的两个按自身编号改名，未被勾选的 03.mp4 原样保留
    moved_dir = data_dir / "ANIME_000001"
    assert {path.name for path in moved_dir.iterdir()} == {
        "episode_000001.mp4",
        "episode_000002.mp4",
        "03.mp4",
    }
    by_alias = {child["alias"]: child for child in children["items"]}
    assert by_alias["第一集"]["file_path"] == str(moved_dir / "episode_000001.mp4")


def test_execute_child_code_name_renames_children(client: TestClient, tmp_path: Path) -> None:
    """二级按自身编号改名：末段 == 编号 + 后缀，没勾选的同目录条目不动（R-017 / D-05）。"""
    _archive_dir, data_dir = _configure(client, tmp_path)
    folder = tmp_path / "downloads" / "某动画"
    folder.mkdir(parents=True)
    for name in ("01.mp4", "02.mp4", "海报.jpg"):
        (folder / name).write_text("a", encoding="utf-8")
    (folder / "花絮").mkdir()
    record = _download(client, folder, type_id=ANIME)

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "download",
            "items": [
                {
                    "download_id": record["id"],
                    "title": "某动画",
                    "type_id": ANIME,
                    "children": [{"name": "01.mp4"}, {"name": "花絮"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    resource_id = response.json()["items"][0]["resource_id"]
    children = client.get(f"/api/resources/{resource_id}/children").json()
    by_code = {child["code"]: child for child in children["items"]}
    assert set(by_code) == {"episode_000001", "episode_000002"}
    assert Path(by_code["episode_000001"]["file_path"]).name == "episode_000001.mp4"
    # 目录型二级没有后缀，落盘名就是编号本身
    assert Path(by_code["episode_000002"]["file_path"]).name == "episode_000002"
    moved_dir = data_dir / "ANIME_000001"
    assert {path.name for path in moved_dir.iterdir()} == {
        "episode_000001.mp4",
        "episode_000002",
        "02.mp4",
        "海报.jpg",
    }


def test_execute_download_moves_file_and_marks_archived(client: TestClient, tmp_path: Path) -> None:
    _archive_dir, data_dir = _configure(client, tmp_path)
    source = tmp_path / "downloads" / "某漫画.zip"
    source.parent.mkdir()
    source.write_text("zip", encoding="utf-8")
    record = _download(client, source)

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "download",
            "items": [{"download_id": record["id"], "title": "某漫画", "type_id": COMIC}],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["succeeded"] == 1
    assert body["failed"] == 0
    item = body["items"][0]
    assert item["code"] == "COMIC_000001"
    assert item["file_path"] == str(data_dir / "COMIC_000001.zip")
    assert (data_dir / "COMIC_000001.zip").is_file()
    assert not source.exists()
    assert client.get(f"/api/downloads/{record['id']}").json()["download_status_id"] == 103
    listing = client.get("/api/resources").json()
    assert listing["total"] == 1
    assert listing["items"][0]["code"] == "COMIC_000001"


def test_execute_scan_creates_children_with_inherited_fields(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番"
    folder = scope / "某动画"
    folder.mkdir(parents=True)
    for name in ("01.mp4", "02.mp4"):
        (folder / name).write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "alias": "某动画别名",
                    "date": "2025-01-01",
                    "children": [
                        {
                            "name": "01.mp4",
                            "title": "第一集",
                            "alias": "第1话",
                            "correction_id": 601,
                            "extras": [{"field_id": 706, "value": "01"}],
                        },
                        {"name": "02.mp4"},
                    ],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    assert item["code"] == "ANIME_000001"
    assert len(item["children"]) == 2
    assert (data_dir / "ANIME_000001" / "episode_000001.mp4").is_file()
    # 标题由改名前的路径推出来，不会因为改名变成编号
    assert {child["title"] for child in item["children"]} == {"第一集", "02"}
    children = client.get(f"/api/resources/{item['resource_id']}/children").json()
    assert len(children["items"]) == 2
    assert {child["level"] for child in children["items"]} == {1}
    assert {child["date"] for child in children["items"]} == {"2025-01-01"}
    first = next(child for child in children["items"] if child["alias"] == "第1话")
    assert first["correction_id"] == 601
    detail = client.get(f"/api/resources/{first['id']}").json()
    assert [extra["value"] for extra in detail["extras"]] == ["01"]


def test_execute_child_rename_rollback_restores_names(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """二级改名后写资源失败：文件名逆序改回原名，源目录整体搬回（R-017）。"""
    archive_dir, data_dir = _configure(client, tmp_path)
    folder = archive_dir / "某动画"
    folder.mkdir()
    for name in ("01.mp4", "02.mp4", "03.mp4"):
        (folder / name).write_text("a", encoding="utf-8")

    from se_manager.features.archive.application import writer
    from se_manager.features.resource.application.errors import ValidationError

    original = writer.create_resource
    calls = {"count": 0}

    def flaky(*args: object, **kwargs: object) -> dict[str, object]:
        calls["count"] += 1
        # 第 1 次建一级资源，第 2、3 次建两个二级：让第二个二级写入失败
        if calls["count"] == 3:
            raise ValidationError("注入的二级写入失败")
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(writer, "create_resource", flaky)

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "children": [{"name": "01.mp4"}, {"name": "02.mp4"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["succeeded"], body["failed"]) == (0, 1)
    assert "注入的二级写入失败" in body["errors"][0]["reason"]
    # 两个二级都已改成编号，回滚把它们逆序改回原名，再把整个目录搬回归档目录
    assert {path.name for path in folder.iterdir()} == {"01.mp4", "02.mp4", "03.mp4"}
    assert list(data_dir.iterdir()) == []
    assert client.get("/api/resources").json()["total"] == 0


def test_execute_single_file_source_with_children_fails(client: TestClient, tmp_path: Path) -> None:
    archive_dir, data_dir = _configure(client, tmp_path)
    source = archive_dir / "单文件.cbz"
    source.write_text("x", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(source),
                    "title": "单文件",
                    "type_id": COMIC,
                    "children": [{"name": "里面的"}],
                }
            ],
        },
    )

    # 归档侧是「逐条失败项」而不是 400：整批只有一个条目，所以整条失败。
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["succeeded"] == 0
    assert body["failed"] == 1
    assert "单文件一级资源不能包含二级条目" in body["errors"][0]["reason"]
    assert list(data_dir.iterdir()) == []


def test_execute_reports_failure_per_item_and_writes_warn(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    (archive_dir / "2025冬番").mkdir()
    missing = archive_dir / "2025冬番" / "不存在"
    response = client.post(
        "/api/archive/execute",
        json={"source": "scan", "items": [{"path": str(missing), "title": "缺失"}]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["succeeded"] == 0
    assert body["failed"] == 1
    assert "不存在" in body["errors"][0]["reason"]
    logs = client.get("/api/logs", params={"level": "WARN"}).json()["items"]
    assert any("归档失败" in item["summary"] for item in logs)


def test_execute_requires_data_main_dir(client: TestClient, tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    client.post(
        "/api/configs", json={"path": str(archive_dir), "type_id": ARCHIVE_DIR, "is_main": True}
    )

    response = client.post(
        "/api/archive/execute",
        json={"source": "scan", "items": [{"path": str(archive_dir), "title": "x"}]},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "archive_invalid"
    assert "数据目录" in response.json()["message"]


def test_preview_codes_is_read_only(client: TestClient, tmp_path: Path) -> None:
    _archive_dir, _data_dir = _configure(client, tmp_path)

    first = client.post("/api/archive/preview-codes", json={"type_ids": [ANIME, ANIME]}).json()
    second = client.post("/api/archive/preview-codes", json={"type_ids": [ANIME]}).json()

    assert first["codes"] == ["ANIME_000001", "ANIME_000002"]
    assert second["codes"] == ["ANIME_000001"]


def test_preview_codes_rejects_unknown_or_second_level_type(
    client: TestClient, tmp_path: Path
) -> None:
    _archive_dir, _data_dir = _configure(client, tmp_path)

    unknown = client.post("/api/archive/preview-codes", json={"items": [{"type_id": 999}]})
    assert unknown.status_code == 400, unknown.text
    assert unknown.json()["code"] == "archive_invalid"

    unknown_ids = client.post("/api/archive/preview-codes", json={"type_ids": [999]})
    assert unknown_ids.status_code == 400, unknown_ids.text
    assert unknown_ids.json()["code"] == "archive_invalid"

    child = client.post("/api/archive/preview-codes", json={"items": [{"type_id": EPISODE}]})
    assert child.status_code == 400, child.text
    assert "一级资源类型" in child.json()["message"]


def _author(client: TestClient, name: str) -> dict[str, object]:
    response = client.post("/api/authors", json={"name": name})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_child_author_is_explicit_or_inherited(client: TestClient, tmp_path: Path) -> None:
    """二级显式填作者就用它，不填继承一级的作者（R-016，后端早已实现，这里固化）。"""
    archive_dir, _data_dir = _configure(client, tmp_path)
    parent_author = _author(client, "一级作者")
    child_author = _author(client, "二级作者")
    folder = archive_dir / "某动画"
    folder.mkdir()
    for name in ("01.mp4", "02.mp4"):
        (folder / name).write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "author_id": parent_author["id"],
                    "children": [
                        {"name": "01.mp4", "author_id": child_author["id"], "alias": "显式作者"},
                        {"name": "02.mp4", "alias": "继承作者"},
                    ],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    listing = client.get(f"/api/resources/{response.json()['items'][0]['resource_id']}/children")
    children = listing.json()["items"]
    # 按别名取，避免依赖二级文件名（S4 改名后文件名会变成编号）
    by_alias = {child["alias"]: child for child in children}
    assert by_alias["显式作者"]["author_name"] == "二级作者"
    assert by_alias["继承作者"]["author_name"] == "一级作者"


def test_replace_mode_drops_existing_resources_of_author(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    author = _author(client, "某作者")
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
            "source": "scan",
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
    assert existing["code"] != other["code"]
    listing = client.get("/api/resources").json()
    titles = {item["title"] for item in listing["items"]}
    assert titles == {"新资源", "别人的资源"}
    assert listing["total"] == 2


def test_replace_mode_requires_author_on_every_item(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    scope = archive_dir / "新番"
    scope.mkdir()

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "mode": "replace",
            "items": [{"path": str(scope), "title": "新资源", "type_id": ANIME}],
        },
    )

    assert response.status_code == 400
    assert "作者" in response.json()["message"]


def test_execute_scan_keeps_prefilled_resource_fields(client: TestClient, tmp_path: Path) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    scope = archive_dir / "某片"
    scope.mkdir()
    (scope / "x.mp4").write_text("a", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(scope),
                    "title": "某片",
                    "type_id": 204,
                    "alias": "某片别名",
                    "correction_id": 601,
                    "cover_path": "D:/covers/a.jpg",
                    "remark": "归档备注",
                    "date": "2025-02-02",
                    "extras": [{"field_id": 701, "value": "声优A"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    detail = client.get(f"/api/resources/{item['resource_id']}").json()
    assert detail["alias"] == "某片别名"
    assert detail["correction_id"] == 601
    assert detail["cover_path"] == "D:/covers/a.jpg"
    assert detail["remark"] == "归档备注"
    assert detail["date"] == "2025-02-02"
    assert [extra["value"] for extra in detail["extras"]] == ["声优A"]


def test_children_default_to_second_level_type_and_preview_matches(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番"
    folder = scope / "某动画"
    folder.mkdir(parents=True)
    for name in ("01.mp4", "02.mp4"):
        (folder / name).write_text("a", encoding="utf-8")

    preview = client.post(
        "/api/archive/preview-codes",
        json={
            "items": [
                {"type_id": ANIME, "children": [None, None]},
                {"type_id": ANIME, "children": []},
            ]
        },
    ).json()

    assert preview["codes"] == ["ANIME_000001", "ANIME_000002"]
    assert preview["children"] == [["episode_000001", "episode_000002"], []]

    response = client.post(
        "/api/archive/execute",
        json={
            "source": "scan",
            "items": [
                {
                    "path": str(folder),
                    "title": "某动画",
                    "type_id": ANIME,
                    "children": [{"name": "01.mp4"}, {"name": "02.mp4"}],
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    assert item["code"] == "ANIME_000001"
    assert [child["code"] for child in item["children"]] == [
        "episode_000001",
        "episode_000002",
    ]
    children = client.get(f"/api/resources/{item['resource_id']}/children").json()
    assert [child["type_label"] for child in children["items"]] == ["剧集", "剧集"]


def _replace_setup(
    client: TestClient, tmp_path: Path
) -> tuple[Path, Path, dict[str, object], Path]:
    """覆盖归档用的现场：一个已有资源 + 它的数据目录文件。"""
    archive_dir, data_dir = _configure(client, tmp_path)
    author = _author(client, "某作者")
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


def test_replace_aborts_and_keeps_old_data_when_any_item_missing(
    client: TestClient, tmp_path: Path
) -> None:
    archive_dir, _data_dir, author, old_dir = _replace_setup(client, tmp_path)
    good = archive_dir / "新番"
    good.mkdir()
    (good / "01.mp4").write_text("new", encoding="utf-8")

    response = client.post(
        "/api/archive/execute",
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
    assert body["aborted"] is True
    assert (body["succeeded"], body["failed"], body["replaced"]) == (0, 1, 0)
    assert "源路径不存在" in body["errors"][0]["reason"]
    listing = client.get("/api/resources", params={"keyword": "旧资源"}).json()
    assert listing["total"] == 1
    assert old_dir.is_dir() and (old_dir / "01.mp4").is_file()
    assert (good / "01.mp4").is_file()


def test_replace_rolls_back_files_and_rows_when_write_fails(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive_dir, _data_dir, author, old_dir = _replace_setup(client, tmp_path)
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
            "source": "scan",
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


def test_execute_empty_dir_is_pruned_after_last_item(client: TestClient, tmp_path: Path) -> None:
    """源子目录的最后一条归档后，该子目录被清掉；主目录本身不动（R-031）。"""
    archive_dir, data_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番"
    (scope / "某动画").mkdir(parents=True)

    response = client.post(
        "/api/archive/execute",
        json={"source": "scan", "items": [{"path": str(scope / "某动画"), "title": "某动画"}]},
    )

    assert response.status_code == 200, response.text
    assert (data_dir / "OTHER_000001").is_dir()
    assert not scope.exists()
    assert archive_dir.is_dir()
    log = client.get("/api/logs", params={"keyword": "归档完成"}).json()["items"][0]
    content = client.get(f"/api/logs/{log['id']}").json()["content"]
    assert "清理空目录" in str(content)


def test_execute_empty_dir_left_alone_when_siblings_remain(
    client: TestClient, tmp_path: Path
) -> None:
    """同目录还有其它条目时源目录保留，也不算失败（R-031）。"""
    archive_dir, _data_dir = _configure(client, tmp_path)
    scope = archive_dir / "2025冬番"
    (scope / "某动画").mkdir(parents=True)
    (scope / "另一部").mkdir()

    response = client.post(
        "/api/archive/execute",
        json={"source": "scan", "items": [{"path": str(scope / "某动画"), "title": "某动画"}]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["succeeded"], body["failed"]) == (1, 0)
    assert scope.is_dir()
    assert (scope / "另一部").is_dir()
