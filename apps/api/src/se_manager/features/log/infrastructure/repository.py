"""日志仓储：log 表只有 time / type / content 三列（type 存级别）。"""

from __future__ import annotations

import sqlite3
from typing import Any

_SELECT_SQL = "SELECT id, time, type, content FROM log"


def insert_log(conn: sqlite3.Connection, *, time: str, level: str, content: str) -> int:
    cursor = conn.execute(
        "INSERT INTO log (time, type, content) VALUES (?, ?, ?)",
        (time, level, content),
    )
    return int(cursor.lastrowid or 0)


def list_logs(
    conn: sqlite3.Connection,
    *,
    page: int,
    size: int,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[list[sqlite3.Row], int]:
    clause, params = _where(level, keyword, date_from, date_to)
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM log WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {clause} ORDER BY time DESC, id DESC LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def list_all_logs(
    conn: sqlite3.Connection,
    *,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[sqlite3.Row]:
    """导出用：当前筛选条件下的全部日志，不分页（R-048）。"""
    clause, params = _where(level, keyword, date_from, date_to)
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {clause} ORDER BY time DESC, id DESC", params
    ).fetchall()
    return list(rows)


def get_log(conn: sqlite3.Connection, log_id: int) -> sqlite3.Row | None:
    from typing import cast

    row = conn.execute(f"{_SELECT_SQL} WHERE id = ?", (log_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def _where(
    level: str | None,
    keyword: str | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[str, list[Any]]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if level:
        clauses.append("type = ?")
        params.append(level)
    if keyword:
        clauses.append("content LIKE ?")
        params.append(f"%{keyword}%")
    if date_from:
        clauses.append("time >= ?")
        params.append(f"{date_from} 00:00:00")
    if date_to:
        clauses.append("time <= ?")
        params.append(f"{date_to} 23:59:59")
    return " AND ".join(clauses), params
