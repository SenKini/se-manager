"""对账仓储：全部是只读查询，禁止出现 INSERT/UPDATE/DELETE（R-038）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.reconcile.domain.models import Scope


def list_resources(conn: sqlite3.Connection, scope: Scope) -> list[dict[str, Any]]:
    """按资源类型过滤后的全部资源（含二级），用于编号匹配与差异比对。

    选中的一级类型连同其下级二级类型一起纳入：二级行存的是自己的二级类型
    （如 203 动画 → 606 剧集），只按 203 过滤会把它们全部漏掉。
    """
    sql = "SELECT id, code, title, type_id, parent_id, level, file_path FROM resource"
    params: list[Any] = []
    if not scope.all_types:
        type_ids = expand_type_ids(conn, scope.type_ids)
        placeholders = ",".join("?" for _ in type_ids)
        sql += f" WHERE type_id IN ({placeholders})"
        params.extend(type_ids)
    sql += " ORDER BY id"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def expand_type_ids(conn: sqlite3.Connection, type_ids: tuple[int, ...]) -> list[int]:
    """选中的类型 + 其全部下级类型（资源类型只有两层，仍用递归以兼容以后加深）。"""
    placeholders = ",".join("?" for _ in type_ids)
    rows = conn.execute(
        f"""
        WITH RECURSIVE sub(id) AS (
            SELECT id FROM resource_type WHERE id IN ({placeholders})
            UNION
            SELECT child.id FROM resource_type AS child JOIN sub ON child.parent_id = sub.id
        )
        SELECT id FROM sub ORDER BY id
        """,
        list(type_ids),
    ).fetchall()
    return [int(row["id"]) for row in rows]


def type_prefixes(conn: sqlite3.Connection, type_ids: list[int]) -> set[str]:
    """选中类型（含下级）的编号前缀，用来判断未登记条目属于哪一类。"""
    if not type_ids:
        return set()
    placeholders = ",".join("?" for _ in type_ids)
    rows = conn.execute(
        f"SELECT key FROM resource_type WHERE id IN ({placeholders})",
        type_ids,
    ).fetchall()
    return {str(row["key"]).upper() for row in rows if row["key"]}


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
