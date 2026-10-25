"""对账扫描器与任务回收（R-036, R-038）。"""

from __future__ import annotations

import time
from pathlib import Path

from se_manager.core.db import Database
from se_manager.features.reconcile.application import jobs
from se_manager.features.reconcile.domain import models
from se_manager.features.reconcile.infrastructure import scanner


def _make_files(root: Path, count: int) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        (root / f"file-{index:03d}.txt").write_text("x", encoding="utf-8")


def test_scan_tree_returns_entries_and_skips_missing_root(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    _make_files(root, 3)
    (root / "sub").mkdir()
    (root / "sub" / "inner.txt").write_text("x", encoding="utf-8")

    result = scanner.scan_tree(root)

    assert result.cancelled is False
    paths = {Path(entry.path).name for entry in result.entries}
    assert {"file-000.txt", "file-002.txt", "sub", "inner.txt"} <= paths
    assert result.skipped_dirs == []

    missing = scanner.scan_tree(tmp_path / "missing")
    assert missing.entries == []
    assert missing.skipped_dirs == [str(tmp_path / "missing")]


def test_scan_tree_cancel_keeps_partial_entries(tmp_path: Path) -> None:
    root = tmp_path / "big"
    _make_files(root, 40)
    seen: list[int] = []

    def on_progress(scanned: int, _current: str) -> None:
        seen.append(scanned)

    result = scanner.scan_tree(
        root,
        on_progress=on_progress,
        is_cancelled=lambda: bool(seen) and seen[-1] >= 10,
        progress_every=5,
    )

    assert result.cancelled is True
    assert 0 < len(result.entries) < 40


def test_job_registry_keeps_latest_twenty(tmp_path: Path, database: Database) -> None:
    root = tmp_path / "root"
    root.mkdir()
    scope = models.Scope(dir_type_id=models.DIR_TYPE_RESOURCE)
    first = jobs.start(database, scope, root, {"dir_type_label": "资源"})
    _wait_done(first.job_id)

    for _ in range(20):
        jobs.start(database, scope, root, {"dir_type_label": "资源"})

    with jobs._lock:
        assert len(jobs._jobs) == jobs.MAX_JOBS
        assert first.job_id not in jobs._jobs


def _wait_done(job_id: str, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if jobs.get(job_id).status in models.TERMINAL_STATUSES:
            return
        time.sleep(0.02)
    raise AssertionError("对账任务没有在超时前结束")
