"""归档文件操作：扫描目录、按编号移动、回滚与改名（R-006 / R-011）。"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from se_manager.features.archive.domain.models import (
    DirNode,
    ScanEntry,
    is_within,
    naming_target,
    same_drive,
)

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

_SIZE_SCAN_LIMIT = 5000


class MoveError(RuntimeError):
    """文件移动失败（源缺失、跨盘、同名冲突、目标不可写）。"""


def scan_directory(scope: Path) -> list[ScanEntry]:
    """列扫描范围内的条目；目录附带下一层子条目（最多两级，R-002）。"""
    if not scope.is_dir():
        raise MoveError(f"扫描范围不是目录: {scope}")
    entries: list[ScanEntry] = []
    for child in sorted(scope.iterdir(), key=_sort_key):
        children: tuple[ScanEntry, ...] = ()
        if child.is_dir():
            children = tuple(
                _make_entry(grandchild, with_children=False)
                for grandchild in sorted(child.iterdir(), key=_sort_key)
            )
        entries.append(_replace_children(_make_entry(child, with_children=False), children))
    return entries


def list_entries(scope: Path) -> list[ScanEntry]:
    """列一个目录下的**直接条目**（只一层），给下载来源拆二级用（R-015）。

    与 `scan_directory` 的区别：不递归、不算整棵子树大小——下载目录里可能有上万个文件，
    走 `_tree_size` 会把「列一下有什么」变成一次全量深扫。
    """
    if not scope.is_dir():
        raise MoveError(f"目录不存在: {scope}")
    entries: list[ScanEntry] = []
    for child in sorted(scope.iterdir(), key=_sort_key):
        stat = child.stat()
        entries.append(
            ScanEntry(
                name=child.name,
                path=str(child),
                is_dir=child.is_dir(),
                size_bytes=0 if child.is_dir() else stat.st_size,
                modified_at=datetime.fromtimestamp(stat.st_mtime).strftime(TIME_FORMAT),
                children=(),
            )
        )
    return entries


def list_dir_nodes(scope: Path) -> list[DirNode]:
    """只列直接子目录，带上是否有下一层与直接条目数（懒加载目录树用，不递归统计大小）。"""
    if not scope.is_dir():
        raise MoveError(f"目录不存在: {scope}")
    nodes: list[DirNode] = []
    for child in sorted(scope.iterdir(), key=_sort_key):
        try:
            # junction/symlink 指向目录树外时跳过，避免列出点不开、还会泄露外部条目数的节点。
            if not child.is_dir() or not is_within(child, scope):
                continue
            entries = list(child.iterdir())
        except OSError:
            # 单个子目录不可读（权限/占用/刚被删）不应让整棵树加载失败。
            continue
        nodes.append(
            DirNode(
                name=child.name,
                path=str(child),
                entry_count=len(entries),
                has_subdirs=any(entry.is_dir() for entry in entries),
            )
        )
    return nodes


def check_move(source: Path, target_dir: Path, code: str) -> str | None:
    """只判定能否移动、不搬文件：返回中文原因，None 表示可行。

    预检与 `move_into` 共用这一套判定，避免「预检放行、搬的时候才报错」。
    """
    if not source.exists():
        return f"源路径不存在: {source}"
    if not target_dir.is_dir():
        return f"目标目录不存在: {target_dir}"
    if not os.access(target_dir, os.W_OK):
        return f"目标目录不可写: {target_dir}"
    if not same_drive(source, target_dir):
        return f"不支持跨盘移动：{source.anchor} → {target_dir.anchor}"
    destination = naming_target(source, target_dir, code)
    if destination.exists():
        return f"目标已存在同名文件，不自动加后缀: {destination.name}"
    return None


def move_into(source: Path, target_dir: Path, code: str) -> Path:
    """把一级条目移动到数据目录并以编号命名；目录整体移动（R-006）。"""
    reason = check_move(source, target_dir, code)
    if reason is not None:
        raise MoveError(reason)
    destination = naming_target(source, target_dir, code)
    try:
        shutil.move(str(source), str(destination))
    except OSError as error:
        raise MoveError(f"移动失败: {error}") from error
    return destination


def move_back(moved: Path, original: Path) -> None:
    """回滚：把已移动的条目放回原位置（R-011）。"""
    try:
        original.parent.mkdir(parents=True, exist_ok=True)
        if not original.exists():
            shutil.move(str(moved), str(original))
    except OSError as error:
        raise MoveError(f"回滚失败，文件停留在 {moved}: {error}") from error


def prune_empty_dir(path: Path, *, protected: Iterable[Path]) -> bool:
    """删掉搬空的源目录；非空、不是目录、命中保护清单都原样保留（R-031）。

    只清一层：归档搬走的是 `path` 的直接条目，孙目录是否跟着变空不归这一趟管。
    """
    if not path.is_dir() or any(_same_path(path, guard) for guard in protected):
        return False
    try:
        if any(path.iterdir()):
            return False
        path.rmdir()
    except OSError:
        return False
    return True


def rename_path(path: Path, new_name: str) -> Path:
    """在父目录内改名（二级改名同步磁盘，R-021）。"""
    clean = new_name.strip()
    if not clean or any(sep in clean for sep in ("/", "\\")):
        raise MoveError(f"文件名不合法: {new_name}")
    target = path.with_name(clean)
    if target.exists() and target != path:
        raise MoveError(f"目标已存在同名条目: {clean}")
    try:
        path.rename(target)
    except OSError as error:
        raise MoveError(f"改名失败: {error}") from error
    return target


def _same_path(left: Path, right: Path) -> bool:
    """两条路径是否指向同一个目录（Windows 下大小写与盘符不敏感）。"""
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def _make_entry(path: Path, *, with_children: bool) -> ScanEntry:
    stat = path.stat()
    children: tuple[ScanEntry, ...] = ()
    if with_children and path.is_dir():
        children = tuple(_make_entry(child, with_children=False) for child in path.iterdir())
    return ScanEntry(
        name=path.name,
        path=str(path),
        is_dir=path.is_dir(),
        size_bytes=_tree_size(path),
        modified_at=datetime.fromtimestamp(stat.st_mtime).strftime(TIME_FORMAT),
        children=children,
    )


def _sort_key(path: Path) -> tuple[bool, str]:
    return (not path.is_dir(), path.name.lower())


def _replace_children(entry: ScanEntry, children: tuple[ScanEntry, ...]) -> ScanEntry:
    return ScanEntry(
        name=entry.name,
        path=entry.path,
        is_dir=entry.is_dir,
        size_bytes=entry.size_bytes,
        modified_at=entry.modified_at,
        children=children,
    )


def _tree_size(path: Path) -> int:
    if not path.is_dir():
        return path.stat().st_size
    total = 0
    seen = 0
    for root, _dirs, names in os.walk(path):
        for name in names:
            seen += 1
            if seen > _SIZE_SCAN_LIMIT:
                return total
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total
