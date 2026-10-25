"""对账仓储：全部是只读查询，禁止出现 INSERT/UPDATE/DELETE（R-038）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.reconcile.domain.models import Scope


def list_resources(conn: sqlite3.Connection, scope: Scope) -> list[dict[str, Any]]:
    """按资源类型过滤后的全部资源（含二级），用于编号匹配与差异比对。"""
    sql = "SELECT id, code, title, type_id, parent_id, level, file_path FROM resource"
    params: list[Any] = []
    if not scope.all_types:
        placeholders = ",".join("?" for _ in scope.type_ids)
        sql += f" WHERE type_id IN ({placeholders})"
        params.extend(scope.type_ids)
    sql += " ORDER BY id"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def list_sequences(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT prefix, last_serial FROM resource_code_sequence ORDER BY prefix")
    return [dict(row) for row in rows.fetchall()]


def list_orphan_extras(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """扩展值指向不存在的资源或字段定义（正常外键下不该出现）。"""
    rows = conn.execute(
        """
        SELECT re.id AS extra_id, re.resource_id, re.field_id, re.value,
               r.code AS resource_code, f.key AS field_key
        FROM resource_extra AS re
        LEFT JOIN resource AS r ON r.id = re.resource_id
        LEFT JOIN resource_type_field AS f ON f.id = re.field_id
        WHERE r.id IS NULL OR f.id IS NULL
        ORDER BY re.id
        """
    )
    return [dict(row) for row in rows.fetchall()]


def type_labels(conn: sqlite3.Connection, type_ids: tuple[int, ...]) -> list[dict[str, Any]]:
    if not type_ids:
        return []
    placeholders = ",".join("?" for _ in type_ids)
    rows = conn.execute(
        f"SELECT id, label FROM resource_type WHERE id IN ({placeholders}) ORDER BY id",
        list(type_ids),
    )
    return [dict(row) for row in rows.fetchall()]
