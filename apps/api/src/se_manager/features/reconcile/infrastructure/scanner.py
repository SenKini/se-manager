"""目录扫描器：递归遍历、进度回调与取消（R-036, R-038, R-056）。

扫描只读：不创建、不修改、不删除任何文件；不可读目录跳过并在结果里记账。
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ProgressCallback = Callable[[int, str], None]
CancelCheck = Callable[[], bool]


@dataclass(slots=True)
class ScannedEntry:
    path: str
    is_dir: bool


@dataclass(slots=True)
class ScanResult:
    entries: list[ScannedEntry]
    skipped_dirs: list[str]
    cancelled: bool


class ScanCancelledError(RuntimeError):
    """扫描被用户中断（保留已扫描条目由调用方处理）。"""


def scan_tree(
    root: Path,
    *,
    on_progress: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
    progress_every: int = 200,
) -> ScanResult:
    """深度优先遍历 root（不含 root 本身）。取消时返回已完成部分。"""
    entries: list[ScannedEntry] = []
    skipped: list[str] = []
    stack: list[Path] = [root]
    while stack:
        current = stack.pop()
        try:
            iterator = os.scandir(current)
        except OSError:
            skipped.append(str(current))
            continue
        with iterator:
            for dir_entry in iterator:
                if is_cancelled is not None and is_cancelled():
                    return ScanResult(entries=entries, skipped_dirs=skipped, cancelled=True)
                is_dir = dir_entry.is_dir(follow_symlinks=False)
                entries.append(ScannedEntry(path=str(Path(dir_entry.path)), is_dir=is_dir))
                if is_dir:
                    stack.append(Path(dir_entry.path))
                if on_progress is not None and len(entries) % progress_every == 0:
                    on_progress(len(entries), dir_entry.path)
    return ScanResult(entries=entries, skipped_dirs=skipped, cancelled=False)
