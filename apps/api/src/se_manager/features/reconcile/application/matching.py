"""对账匹配规则：磁盘条目对应到资源行，编号优先、其次 file_path。

单独成模块，避免读用例 queries.py 超出单文件体积预算。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from se_manager.features.reconcile.infrastructure import scanner


def code_index(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """按资源编号建索引，同一编号只留第一条。"""
    index: dict[str, dict[str, Any]] = {}
    for row in rows:
        code = text(row["code"])
        if code:
            index.setdefault(code, row)
    return index


def entry_code(entry: scanner.ScannedEntry) -> str:
    """目录名即编号；单文件取去掉扩展名的文件名（归档按编号命名，R-006）。"""
    name = Path(entry.path).name
    return name if entry.is_dir else (Path(name).stem or name)


def normalize(path: str) -> str:
    return os.path.normcase(str(Path(path)))


def match_resource(
    entry: scanner.ScannedEntry,
    by_code: dict[str, dict[str, Any]],
    roots: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """先按编号匹配一级条目，再回退到 file_path。"""
    found = by_code.get(entry_code(entry))
    if found is not None:
        return found
    target = normalize(entry.path)
    for row in roots:
        raw = text(row["file_path"])
        if raw and normalize(raw) == target:
            return row
    return None


def match_child(
    entry: scanner.ScannedEntry, child_rows: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """二级条目按编号或文件名/file_path 匹配。"""
    code = entry_code(entry)
    name = Path(entry.path).name
    target = normalize(entry.path)
    for row in child_rows:
        if text(row["code"]) == code:
            return row
        raw = text(row["file_path"])
        if raw and (normalize(raw) == target or Path(raw).name == name):
            return row
    return None


def text(value: object) -> str | None:
    return None if value is None else str(value)
