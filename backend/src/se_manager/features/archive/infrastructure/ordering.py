"""条目顺序：目录在前、文件在后，同类按资源管理器的名称规则排。

资源管理器用 `StrCmpLogicalW` 排序：数字段按数值比（第2卷 < 第10卷），中文按系统
排序规则（中文系统即拼音）。Python 的 `str` 排序按码位，中文名字会排成另一套顺序，
所以这里直接调系统 API；非 Windows（开发/测试）退回等价的自然序近似实现。
"""

from __future__ import annotations

import ctypes
import re
import sys
from collections.abc import Callable, Iterable
from functools import cmp_to_key
from pathlib import Path
from typing import cast

Comparator = Callable[[str, str], int]


def sort_paths(paths: Iterable[Path]) -> list[Path]:
    """按资源管理器的显示顺序排序：目录在前，各自按名称比较。"""
    directories: list[Path] = []
    files: list[Path] = []
    for path in paths:
        (directories if path.is_dir() else files).append(path)
    key = cmp_to_key(_compare_path_names)
    return sorted(directories, key=key) + sorted(files, key=key)


def _compare_path_names(left: Path, right: Path) -> int:
    return _COMPARE(left.name, right.name)


def _build_comparator() -> Comparator:
    return _windows_compare() if sys.platform == "win32" else _natural_compare


def _windows_compare() -> Comparator:
    from ctypes import wintypes

    library = ctypes.WinDLL("shlwapi", use_last_error=True)
    compare = library.StrCmpLogicalW
    compare.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    compare.restype = ctypes.c_int
    return cast(Comparator, compare)


def _natural_compare(left: str, right: str) -> int:
    left_key = _natural_key(left)
    right_key = _natural_key(right)
    return (left_key > right_key) - (left_key < right_key)


def _natural_key(name: str) -> tuple[tuple[int, str | int], ...]:
    """数字段转成整数、其余转小写，保证数字按数值比、大小写不敏感。"""
    parts = re.split(r"(\d+)", name.casefold())
    return tuple((1, int(part)) if part.isdigit() else (0, part) for part in parts)


_COMPARE: Comparator = _build_comparator()
