"""覆盖归档的旧文件暂存：先改名进回收位，提交成功再丢弃，失败原路放回（R-004）。

数据库事务能回滚，文件系统不能；把「删文件」换成「在数据目录内 rename 到 .trash-*」，
就能让两者一起回滚：rename 同盘近乎瞬时，且原路径立即可被新归档复用。
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

TRASH_PREFIX = ".trash-"


@dataclass(slots=True)
class Staged:
    """一次暂存的结果：可 restore（回滚）或 discard（提交）。"""

    directory: Path | None = None
    moved: list[tuple[Path, Path]] = field(default_factory=list)
    skipped: list[dict[str, Any]] = field(default_factory=list)

    def restore(self) -> None:
        """把暂存的条目按相反顺序放回原位，再清掉回收位。"""
        for original, parked in reversed(self.moved):
            if not parked.exists() or original.exists():
                continue
            original.parent.mkdir(parents=True, exist_ok=True)
            try:
                parked.rename(original)
            except OSError:
                continue
        self.moved.clear()
        self._drop_directory()

    def discard(self) -> None:
        """提交后彻底删除暂存内容。"""
        self.moved.clear()
        self._drop_directory()

    def _drop_directory(self) -> None:
        if self.directory is None:
            return
        shutil.rmtree(self.directory, ignore_errors=True)
        self.directory = None


def stage(paths: Iterable[Path], data_dir: Path) -> Staged:
    """把一批路径改名进数据目录内的回收位；目录外、不存在、改名失败的都记入 skipped。"""
    result = Staged()
    for path in paths:
        if not path.exists():
            result.skipped.append({"path": str(path), "reason": "条目已不存在"})
            continue
        if not _within(path, data_dir):
            result.skipped.append({"path": str(path), "reason": "不在数据目录内，文件未暂存"})
            continue
        directory = result.directory or _make_directory(data_dir)
        result.directory = directory
        parked = directory / f"{len(result.moved):04d}-{path.name}"
        try:
            path.rename(parked)
        except OSError as error:
            result.skipped.append({"path": str(path), "reason": f"暂存失败：{error}"})
            continue
        result.moved.append((path, parked))
    if not result.moved:
        result.discard()
    return result


def _make_directory(data_dir: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    directory = data_dir / f"{TRASH_PREFIX}{stamp}-{os.getpid()}"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True
