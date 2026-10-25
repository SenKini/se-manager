"""资源仓储：列表、读取、插入、更新。SQL 集中在这里，其它层不写 SQL。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any, cast

from se_manager.features.resource.domain.models import RESOURCE_TYPE_ROOT_ID

WRITABLE_FIELDS: tuple[str, ...] = (
    "code",
    "title",
    "alias",
    "cover_path",
    "type_id",
    "author_id",
    "correction_id",
    "parent_id",
    "level",
    "date",
    "file_path",
    "file_type_id",
    "remark",
)

_SELECT_SQL = """
    SELECT r.*,
           t.key   AS type_key,
           t.label AS type_label,
           a.name  AS author_name,
           c.label AS correction_label
      FROM resource r
      LEFT JOIN resource_type t ON t.id = r.type_id
      LEFT JOIN author a ON a.id = r.author_id
      LEFT JOIN resource_type c ON c.id = r.correction_id
"""


def list_resources(
    conn: sqlite3.Connection,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    """分页列出资源。只返回一级资源（R-014）。

    ORDER BY date DESC, id DESC：日期为空的行自然排在最后，再按录入顺序倒序。
    """
    clause, params = _where(type_id, keyword)
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM resource r WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {clause} ORDER BY r.date DESC, r.id DESC LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def get_resource(conn: sqlite3.Connection, resource_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_SELECT_SQL} WHERE r.id = ?", (resource_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def insert_resource(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    columns = [name for name in WRITABLE_FIELDS if name in data]
    placeholders = ", ".join("?" for _ in columns)
    cursor = conn.execute(
        f"INSERT INTO resource ({', '.join(columns)}) VALUES ({placeholders})",
        [data[name] for name in columns],
    )
    return int(cursor.lastrowid or 0)


def update_resource(conn: sqlite3.Connection, resource_id: int, data: Mapping[str, Any]) -> None:
    columns = [name for name in WRITABLE_FIELDS if name in data]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    conn.execute(
        f"UPDATE resource SET {assignments} WHERE id = ?",
        (*[data[name] for name in columns], resource_id),
    )


def _where(type_id: int | None, keyword: str | None) -> tuple[str, list[Any]]:
    clauses = ["r.parent_id IS NULL", "r.level = 0"]
    params: list[Any] = []
    if type_id is not None:
        clauses.append("r.type_id = ?")
        params.append(type_id)
    if keyword:
        clauses.append("(r.title LIKE ? OR r.alias LIKE ? OR r.code LIKE ?)")
        params.extend([f"%{keyword}%"] * 3)
    return " AND ".join(clauses), params


def rows_to_mappings(rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def list_resource_types(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """可用于资源表单一层的类型（资源类型大类下的直接子节点）。"""
    rows = conn.execute(
        "SELECT id, key, label FROM resource_type WHERE parent_id = ? ORDER BY id",
        (RESOURCE_TYPE_ROOT_ID,),
    ).fetchall()
    return list(rows)


def list_field_definitions(conn: sqlite3.Connection, type_id: int) -> list[sqlite3.Row]:
    rows = conn.execute(
        "SELECT id, key, label, type, sort_order FROM resource_type_field "
        "WHERE type_id = ? ORDER BY sort_order, id",
        (type_id,),
    ).fetchall()
    return list(rows)


def type_belongs_to_resources(conn: sqlite3.Connection, type_id: int) -> bool:
    """沿 parent_id 向上找，判断该类型是否挂在资源类型大类下。"""
    row = conn.execute(
        """
        WITH RECURSIVE chain(id, parent_id) AS (
            SELECT id, parent_id FROM resource_type WHERE id = ?
            UNION ALL
            SELECT t.id, t.parent_id FROM resource_type t JOIN chain ON t.id = chain.parent_id
        )
        SELECT 1 AS ok FROM chain WHERE id = ?
        """,
        (type_id, RESOURCE_TYPE_ROOT_ID),
    ).fetchone()
    return row is not None
