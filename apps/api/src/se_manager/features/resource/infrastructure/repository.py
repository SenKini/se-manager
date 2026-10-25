"""资源仓储：列表、读取、插入、更新。SQL 集中在这里，其它层不写 SQL。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any, cast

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
