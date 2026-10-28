"""资源写入的类型层级与引用校验：规则在 `checks.py`，这里只负责抛异常（I-02）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from typing import Any

from se_manager.features.resource.application import checks
from se_manager.features.resource.application.errors import ValidationError
from se_manager.features.resource.infrastructure import repository


def ensure_type(conn: sqlite3.Connection, type_id: int | None) -> None:
    _raise_first(checks.type_issue(conn, type_id, root=False))


def ensure_root_type(conn: sqlite3.Connection, type_id: int | None) -> None:
    """一级资源只能用一级资源类型（201–205），不能直接用二级类型（如 606 剧集）。"""
    _raise_first(checks.type_issue(conn, type_id, root=True))


def ensure_child_type(
    conn: sqlite3.Connection, parent_type_id: object, type_id: int | None
) -> None:
    """二级资源只能沿用上级类型，或选上级类型下的三级类型（如 203 动画 → 606 剧集）。"""
    if type_id is None or parent_type_id is None:
        return
    _raise_first(checks.child_type_issue(conn, parent_type_id, type_id))


def ensure_type_for_resource(
    conn: sqlite3.Connection, resource_id: int, type_id: int | None
) -> None:
    """改类型时按层级校验：一级资源只能用一级类型，二级只能沿用上级或其下的二级类型。"""
    row = repository.get_resource(conn, resource_id)
    if row is None:
        return
    if row["parent_id"] is None:
        ensure_root_type(conn, type_id)
        return
    parent = repository.get_resource(conn, int(row["parent_id"]))
    if parent is None:
        return
    ensure_child_type(conn, parent["type_id"], type_id)


def ensure_inside_parent(parent_path: Any, child_path: Any) -> None:
    """搬完文件后复查归属：规则来自 `checks.inside_issue`，这里只抛异常（I-02）。"""
    _raise_first(checks.inside_issue(parent_path, child_path))


def ensure_child_placement(
    conn: sqlite3.Connection,
    parent_row: Mapping[str, Any],
    child_type_id: int | None,
    child_path: str | None,
) -> None:
    """二级资源的落位校验：四条规则一次查完，只抛第一条（R-004 / R-014 / R-016）。"""
    issues = checks.child_issues(
        conn,
        parent_row["type_id"],
        child_type_id,
        parent_level=int(parent_row["level"] or 0),
        parent_path=parent_row["file_path"],
        child_path=child_path,
        parent_file_type=parent_row["file_type_id"],
    )
    _raise_first(issues[0] if issues else None)


def ensure_references(conn: sqlite3.Connection, author_id: object, correction_id: object) -> None:
    """作者与修正情况是外键：先查存在性，避免落库时抛 IntegrityError 变 500。"""
    for issue in checks.reference_issues(conn, author_id, correction_id):
        raise ValidationError(issue)


def _raise_first(issue: str | None) -> None:
    if issue is not None:
        raise ValidationError(issue)
