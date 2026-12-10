"""资源类型选择：二级条目默认继承上级的二级类型（如 203 动画 → 606 剧集）。"""

from __future__ import annotations

import sqlite3

from se_manager.features.resource.infrastructure import repository


def child_type_id(
    conn: sqlite3.Connection, parent_type_id: int | None, requested: int | None
) -> int | None:
    """二级条目的实际类型：显式指定优先，否则取上级类型下的第一个二级类型。"""
    if requested is not None:
        return requested
    if parent_type_id is None:
        return None
    return repository.first_child_type_id(conn, parent_type_id) or parent_type_id
