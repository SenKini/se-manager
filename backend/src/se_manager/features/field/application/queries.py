"""字段查询用例：按类型列表、左侧类型清单与字段计数（R-043）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.field.infrastructure import repository


def list_by_type(conn: sqlite3.Connection, type_id: int) -> list[dict[str, Any]]:
    rows = repository.list_fields(conn, type_id)
    return [
        {**dict(row), "value_count": repository.extra_value_count(conn, int(row["id"]))}
        for row in rows
    ]


def list_groups(conn: sqlite3.Connection, root_id: int) -> list[dict[str, Any]]:
    return [dict(row) for row in repository.list_groups(conn, root_id)]


def applicable_definitions(conn: sqlite3.Connection, type_id: int) -> dict[int, dict[str, Any]]:
    """该资源类型可用的字段定义：自身类型优先，其次祖先类型（R-018）。"""
    definitions: dict[int, dict[str, Any]] = {}
    for candidate in (type_id, *repository.ancestor_chain(conn, type_id)):
        for row in repository.list_fields(conn, candidate):
            definitions.setdefault(int(row["id"]), dict(row))
    return definitions


def all_definitions(conn: sqlite3.Connection) -> dict[int, dict[str, Any]]:
    """全部扩展字段定义，按 id 索引；归档清单导出时把 field_id 换回标签用。"""
    return {int(row["id"]): dict(row) for row in repository.list_all(conn)}
