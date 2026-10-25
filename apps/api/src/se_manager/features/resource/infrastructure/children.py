"""二级资源查询：列表分页与上级上下文。"""

from __future__ import annotations

import sqlite3
from typing import Any

_CHILD_SELECT_SQL = """
    SELECT r.*,
           t.key   AS type_key,
           t.label AS type_label,
           a.name  AS author_name,
           c.label AS correction_label,
           p.code  AS parent_code,
           p.title AS parent_title,
           p.type_id AS parent_type_id
      FROM resource r
      LEFT JOIN resource_type t ON t.id = r.type_id
      LEFT JOIN author a ON a.id = r.author_id
      LEFT JOIN resource_type c ON c.id = r.correction_id
      LEFT JOIN resource p ON p.id = r.parent_id
"""


def list_children_page(
    conn: sqlite3.Connection,
    *,
    parent_id: int | None = None,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    """分页列出全部二级资源，并带上上级编号/类型，供二级资源页面使用。"""
    clause, params = _child_where(
        parent_id=parent_id, type_id=type_id, keyword=keyword, author_id=author_id
    )
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM resource r WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_CHILD_SELECT_SQL} WHERE {clause} ORDER BY r.parent_id, r.id LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def _child_where(
    *,
    parent_id: int | None,
    type_id: int | None,
    keyword: str | None,
    author_id: int | None,
) -> tuple[str, list[Any]]:
    clauses = ["r.level = 1", "r.parent_id IS NOT NULL"]
    params: list[Any] = []
    if parent_id is not None:
        clauses.append("r.parent_id = ?")
        params.append(parent_id)
    if type_id is not None:
        clauses.append("r.type_id = ?")
        params.append(type_id)
    if author_id is not None:
        clauses.append("r.author_id = ?")
        params.append(author_id)
    if keyword:
        clauses.append("(r.title LIKE ? OR r.alias LIKE ? OR r.code LIKE ?)")
        params.extend([f"%{keyword}%"] * 3)
    return " AND ".join(clauses), params
