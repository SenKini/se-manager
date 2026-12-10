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


def scan_tree(
    root: Path,
    *,
    on_progress: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
    progress_every: int = 200,
    max_depth: int | None = None,
) -> ScanResult:
    """深度优先遍历 root（不含 root 本身）。取消时返回已完成部分。

    max_depth 限制向下扫描的层数：root 的直接子项为第 1 层。第 max_depth 层的目录
    会作为条目返回，但不再进入。对账只需要两层（一级资源目录与其直接子项）。
    """
    entries: list[ScannedEntry] = []
    skipped: list[str] = []
    stack: list[tuple[Path, int]] = [(root, 0)]
    while stack:
        current, depth = stack.pop()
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
                child_depth = depth + 1
                if is_dir and (max_depth is None or child_depth < max_depth):
                    stack.append((Path(dir_entry.path), child_depth))
                if on_progress is not None and len(entries) % progress_every == 0:
                    on_progress(len(entries), dir_entry.path)
    return ScanResult(entries=entries, skipped_dirs=skipped, cancelled=False)
