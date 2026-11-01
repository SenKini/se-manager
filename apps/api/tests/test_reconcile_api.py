"""对账接口：五类差异、只读性、取消与导出（R-035 – R-038）。"""

from __future__ import annotations

import time
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.db import Database

RESOURCE_DIR = 402
ARCHIVE_DIR = 401
COMIC = 201


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _main_dir(client: TestClient, tmp_path: Path) -> Path:
    media = tmp_path / "media"
    media.mkdir()
    response = client.post(
        "/api/configs", json={"path": str(media), "type_id": RESOURCE_DIR, "is_main": True}
    )
    assert response.status_code == 201, response.text
    return media


def _resource(client: TestClient, title: str, path: Path | None = None) -> dict[str, object]:
    body: dict[str, object] = {"title": title, "type_id": COMIC}
    if path is not None:
        body["file_path"] = str(path)
    response = client.post("/api/resources", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    return result


def _wait(client: TestClient, job_id: str, timeout: float = 10.0) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        body = client.get(f"/api/reconcile/jobs/{job_id}").json()
        if body["status"] != "running":
            return body
        time.sleep(0.03)
    raise AssertionError("对账任务没有在超时前结束")


def _snapshot(database: Database) -> dict[str, list[tuple[object, ...]]]:
    with database.session() as conn:
        return {
            table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY id")]
            for table in ("resource", "resource_extra", "config")
        } | {
            "resource_code_sequence": [
                tuple(row)
                for row in conn.execute("SELECT * FROM resource_code_sequence ORDER BY prefix")
            ]
        }


def _seed_all_kinds(client: TestClient, database: Database, media: Path) -> None:
    _resource(client, "存在的资源", media / "COMIC_000001")
    (media / "COMIC_000001").mkdir()
    _resource(client, "缺失的资源", media / "missing-dir")
    (media / "stray-file.txt").write_text("x", encoding="utf-8")

    # 重复编号无法再用 SQL 造出来：incremental.sql 的 idx_resource_code_unique
    # 让 resource.code 全局唯一，对账的 duplicate_code 分类因此恒为空（T013）。
    with database.session() as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(
            """
            INSERT INTO resource_extra (resource_id, field_id, value)
            VALUES (999999, 701, '孤儿值')
            """
        )
        conn.execute("UPDATE resource_code_sequence SET last_serial = 0 WHERE prefix = 'COMIC'")
        conn.commit()


def test_reconcile_reports_all_five_kinds_and_is_read_only(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    media = _main_dir(client, tmp_path)
    _seed_all_kinds(client, database, media)
    before = _snapshot(database)

    response = client.post(
        "/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR, "type_ids": [COMIC]}
    )
    assert response.status_code == 202, response.text
    job_id = str(response.json()["job_id"])
    summary = _wait(client, job_id)

    counts = summary["counts"]
    assert set(counts) == {
        "file_missing",
        "unregistered_file",
        "duplicate_code",
        "sequence_anomaly",
        "orphan_extra",
    }
    # 唯一索引上线后重复编号写不进库，这一分类恒为 0；保留它是为了老库的诊断信息。
    assert counts["duplicate_code"] == 0
    for kind, count in counts.items():
        if kind != "duplicate_code":
            assert count >= 1, kind
    assert summary["status"] == "done"
    assert summary["scope"]["dir_type_label"] == "资源"

    missing = client.get(
        f"/api/reconcile/jobs/{job_id}/differences", params={"kind": "file_missing"}
    ).json()
    assert any(item["reason"] == "目录不存在" for item in missing["items"])
    unregistered = client.get(
        f"/api/reconcile/jobs/{job_id}/differences", params={"kind": "unregistered_file"}
    ).json()
    assert any("stray-file.txt" in str(item["path"]) for item in unregistered["items"])

    combined = client.get(
        f"/api/reconcile/jobs/{job_id}/differences", params={"kind": "all"}
    ).json()
    assert combined["kind_label"] == "全部差异"
    assert combined["total"] == sum(counts.values())

    assert _snapshot(database) == before


def test_reconcile_defaults_to_all_types(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    media = _main_dir(client, tmp_path)
    _resource(client, "类型过滤", media / "ANIME_000001")

    response = client.post("/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR})
    assert response.status_code == 202, response.text
    summary = _wait(client, str(response.json()["job_id"]))

    assert summary["scope"]["all_types"] is True
    assert summary["status"] == "done"


def test_reconcile_rejects_unknown_scope_and_job(client: TestClient, tmp_path: Path) -> None:
    _main_dir(client, tmp_path)

    bad_scope = client.post("/api/reconcile/jobs", json={"dir_type_id": 403})
    assert bad_scope.status_code == 400
    assert bad_scope.json()["code"] == "reconcile_invalid"

    missing = client.get("/api/reconcile/jobs/not-a-job")
    assert missing.status_code == 404
    assert missing.json()["code"] == "reconcile_job_not_found"


def test_reconcile_requires_main_dir(client: TestClient) -> None:
    response = client.post("/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR})

    assert response.status_code == 400
    assert response.json()["code"] == "config_main_missing"


def test_reconcile_exports_current_kind(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    media = _main_dir(client, tmp_path)
    _seed_all_kinds(client, database, media)
    response = client.post(
        "/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR, "type_ids": [COMIC]}
    )
    job_id = str(response.json()["job_id"])
    _wait(client, job_id)

    export = client.get(f"/api/reconcile/jobs/{job_id}/export", params={"kind": "file_missing"})
    assert export.status_code == 200, export.text
    assert "spreadsheetml" in export.headers["content-type"]
    workbook = load_workbook(BytesIO(export.content))
    sheet = workbook.active
    assert [cell.value for cell in sheet[1]] == ["编号", "标题", "期望路径", "差异"]
    assert sheet.max_row >= 2

    export_all = client.get(f"/api/reconcile/jobs/{job_id}/export", params={"kind": "all"})
    assert export_all.status_code == 200
    assert load_workbook(BytesIO(export_all.content)).active.title == "全部差异"

    bad_kind = client.get(f"/api/reconcile/jobs/{job_id}/export", params={"kind": "nope"})
    assert bad_kind.status_code == 400


def _resource_dir(
    client: TestClient, media: Path, title: str = "有目录的资源"
) -> tuple[dict[str, object], Path]:
    resource = _resource(client, title, media / "placeholder")
    directory = media / str(resource["code"])
    directory.mkdir()
    patched = client.patch(f"/api/resources/{resource['id']}", json={"file_path": str(directory)})
    assert patched.status_code == 200, patched.text
    return resource, directory


def _child(client: TestClient, parent_id: object, title: str, path: Path) -> dict[str, object]:
    response = client.post(
        "/api/resources",
        json={
            "title": title,
            "type_id": COMIC,
            "parent_id": parent_id,
            "file_path": str(path),
        },
    )
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    return result


def _unregistered_paths(client: TestClient, job_id: str) -> set[str]:
    data = client.get(
        f"/api/reconcile/jobs/{job_id}/differences",
        params={"kind": "unregistered_file", "offset": 0, "limit": 200},
    ).json()
    return {str(item["path"]) for item in data["items"]}


def _config_dir(client: TestClient, path: Path, type_id: int) -> Path:
    path.mkdir(exist_ok=True)
    response = client.post(
        "/api/configs", json={"path": str(path), "type_id": type_id, "is_main": True}
    )
    assert response.status_code == 201, response.text
    return path


def test_reconcile_dir_type_only_narrows_scan_root(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    """目录类型只决定扫描根（R-029 现状说明）：编号 / 流水号 / 孤儿扩展值三类与它无关。

    `repository.list_resources` 只按 type_ids 过滤，完全不看 dir_type_id，
    所以两个目录类型下这三类数量必须相同；只有需要遍历磁盘的「未登记文件」随扫描根变化。
    """
    media = _main_dir(client, tmp_path)
    archive = _config_dir(client, tmp_path / "archive", ARCHIVE_DIR)
    _seed_all_kinds(client, database, media)
    (archive / "archive-stray.txt").write_text("x", encoding="utf-8")

    counts: dict[int, dict[str, int]] = {}
    keys: dict[int, set[str]] = {}
    for dir_type in (ARCHIVE_DIR, RESOURCE_DIR):
        response = client.post(
            "/api/reconcile/jobs", json={"dir_type_id": dir_type, "type_ids": [COMIC]}
        )
        assert response.status_code == 202, response.text
        job_id = str(response.json()["job_id"])
        summary = _wait(client, job_id)
        assert summary["status"] == "done"
        counts[dir_type] = summary["counts"]
        keys[dir_type] = {Path(path).name for path in _unregistered_paths(client, job_id)}

    # 只读库的三类差异不受目录类型影响。
    for kind in ("duplicate_code", "sequence_anomaly", "orphan_extra"):
        assert counts[ARCHIVE_DIR][kind] == counts[RESOURCE_DIR][kind], kind
    assert counts[ARCHIVE_DIR]["sequence_anomaly"] >= 1
    assert counts[ARCHIVE_DIR]["orphan_extra"] >= 1
    assert counts[ARCHIVE_DIR]["duplicate_code"] == 0

    # 未登记文件只看本次扫描的根。
    assert keys[ARCHIVE_DIR] == {"archive-stray.txt"}
    assert keys[RESOURCE_DIR] == {"stray-file.txt"}
    assert counts[ARCHIVE_DIR]["unregistered_file"] == 1
    assert counts[RESOURCE_DIR]["unregistered_file"] == 1


def test_reconcile_scope_payload_is_independent_of_dir_type(
    client: TestClient, database: Database, tmp_path: Path
) -> None:
    """scope 是前端说明文字（`reconcile/scopeNote.ts`）的唯一输入：类型标签与目录标签口径固定。"""
    media = _main_dir(client, tmp_path)
    _config_dir(client, tmp_path / "archive", ARCHIVE_DIR)
    _seed_all_kinds(client, database, media)

    scopes: dict[int, dict[str, object]] = {}
    for dir_type in (ARCHIVE_DIR, RESOURCE_DIR):
        response = client.post(
            "/api/reconcile/jobs", json={"dir_type_id": dir_type, "type_ids": [COMIC]}
        )
        assert response.status_code == 202, response.text
        summary = _wait(client, str(response.json()["job_id"]))
        assert summary["status"] == "done"
        scope = summary["scope"]
        assert isinstance(scope, dict)
        scopes[dir_type] = scope

    assert scopes[ARCHIVE_DIR]["dir_type_id"] == ARCHIVE_DIR
    assert scopes[RESOURCE_DIR]["dir_type_id"] == RESOURCE_DIR
    assert scopes[ARCHIVE_DIR]["dir_type_label"] == "归档"
    assert scopes[RESOURCE_DIR]["dir_type_label"] == "资源"
    assert scopes[ARCHIVE_DIR]["type_labels"] == [{"id": COMIC, "label": "漫画"}]
    assert scopes[RESOURCE_DIR]["type_labels"] == scopes[ARCHIVE_DIR]["type_labels"]


def test_reconcile_matches_entries_by_resource_code(client: TestClient, tmp_path: Path) -> None:
    media = _main_dir(client, tmp_path)
    resource = _resource(client, "路径过期但编号还在", media / "old-name")
    (media / str(resource["code"])).mkdir()

    response = client.post("/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR})
    job_id = str(response.json()["job_id"])
    summary = _wait(client, job_id)

    assert summary["status"] == "done"
    assert summary["counts"]["file_missing"] == 0
    assert _unregistered_paths(client, job_id) == set()


def test_reconcile_skips_second_level_when_resource_has_no_children(
    client: TestClient, tmp_path: Path
) -> None:
    media = _main_dir(client, tmp_path)
    _, directory = _resource_dir(client, media)
    (directory / "ch1.cbz").write_text("x", encoding="utf-8")
    (directory / "cover.jpg").write_text("x", encoding="utf-8")

    response = client.post("/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR})
    job_id = str(response.json()["job_id"])
    summary = _wait(client, job_id)

    assert summary["status"] == "done"
    assert summary["counts"]["unregistered_file"] == 0


def test_reconcile_checks_second_level_only_with_children(
    client: TestClient, tmp_path: Path
) -> None:
    media = _main_dir(client, tmp_path)
    parent, directory = _resource_dir(client, media)
    covered = _child(client, parent["id"], "第一话", directory / "original-name.cbz")
    (directory / f"{covered['code']}.cbz").write_text("x", encoding="utf-8")
    (directory / "extra.cbz").write_text("x", encoding="utf-8")
    (directory / "vol1").mkdir()
    (directory / "vol1" / "deep.cbz").write_text("x", encoding="utf-8")

    response = client.post("/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR})
    job_id = str(response.json()["job_id"])
    summary = _wait(client, job_id)
    assert summary["status"] == "done"

    paths = {Path(path).name for path in _unregistered_paths(client, job_id)}
    # 未匹配的额外文件与目录都算未登记；第三层（vol1 内）不再扫描。
    assert paths == {"extra.cbz", "vol1"}


def test_reconcile_type_filter_includes_second_level_types(
    client: TestClient, tmp_path: Path
) -> None:
    """选一级类型时二级资源一起比对，且不把范围外的已登记条目报成未登记（R-036）。"""
    media = _main_dir(client, tmp_path)
    response = client.post(
        "/api/resources",
        json={"title": "动画父", "type_id": 203, "file_path": str(media / "placeholder")},
    )
    assert response.status_code == 201, response.text
    parent: dict[str, object] = response.json()
    directory = media / str(parent["code"])
    directory.mkdir()
    patched = client.patch(f"/api/resources/{parent['id']}", json={"file_path": str(directory)})
    assert patched.status_code == 200, patched.text
    child = _typed_child(client, parent["id"], "第一话", 606, directory / "original.txt")
    (directory / f"{child['code']}.txt").write_text("x", encoding="utf-8")
    (directory / "extra.txt").write_text("x", encoding="utf-8")
    comic = _resource(client, "范围外的其他类型", media / "placeholder-2")
    (media / str(comic["code"])).mkdir()

    response = client.post(
        "/api/reconcile/jobs", json={"dir_type_id": RESOURCE_DIR, "type_ids": [203]}
    )
    job_id = str(response.json()["job_id"])
    summary = _wait(client, job_id)

    assert summary["status"] == "done"
    # 二级资源的编号文件已登记，只剩多出来的那一个；范围外类型（漫画）不能被当成未登记。
    assert _unregistered_paths(client, job_id) == {str(directory / "extra.txt")}
    assert summary["counts"]["file_missing"] == 0


def test_reconcile_type_filter_hides_unregistered_entries_of_other_prefix(
    client: TestClient, tmp_path: Path
) -> None:
    """类型筛选下，像编号的未登记条目只在属于所选类型时报告（R-036）。"""
    media = _main_dir(client, tmp_path)
    _resource(client, "在库漫画", media / "placeholder")
    (media / "FF_0865.ass").write_text("x", encoding="utf-8")
    (media / "DOUJIN_099999.ass").write_text("x", encoding="utf-8")
    (media / "stray.srt").write_text("x", encoding="utf-8")

    def run(type_ids: list[int] | None) -> set[str]:
        payload: dict[str, object] = {"dir_type_id": RESOURCE_DIR}
        if type_ids is not None:
            payload["type_ids"] = type_ids
        response = client.post("/api/reconcile/jobs", json=payload)
        job_id = str(response.json()["job_id"])
        summary = _wait(client, job_id)
        assert summary["status"] == "done"
        return {Path(path).name for path in _unregistered_paths(client, job_id)}

    # 未登记条目没有类型，只能按编号前缀判断：FF / DOUJIN 不属于漫画，被筛掉；
    # stray.srt 看不出类型，仍然报告，方便发现目录里的散落文件。
    assert run([COMIC]) == {"stray.srt"}
    assert run(None) == {"FF_0865.ass", "DOUJIN_099999.ass", "stray.srt"}


def _typed_child(
    client: TestClient, parent_id: object, title: str, type_id: int, path: Path
) -> dict[str, object]:
    response = client.post(
        "/api/resources",
        json={"title": title, "type_id": type_id, "parent_id": parent_id, "file_path": str(path)},
    )
    assert response.status_code == 201, response.text
    result: dict[str, object] = response.json()
    return result
