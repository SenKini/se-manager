"""审计日志（log 表）读写。

日志是所有业务写用例的横切设施：十个 feature 在同一个连接与事务里往里写。
把这层 SQL 留在 `features/log` 会让每个 feature 反过来依赖另一个 feature，
所以落在这里；`features/log` 只剩 HTTP 面与展示裁剪（摘要、xlsx 表头）。
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from se_manager.core import sql

LOG_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
LEVELS = ("INFO", "WARN", "ERROR")

_SELECT_SQL = "SELECT id, time, type, content FROM log"


def write_log(conn: sqlite3.Connection, *, type: str = "INFO", content: str) -> None:
    """写一条日志；type 是级别，与 log 表的列名保持一致。"""
    level = type.upper()
    if level not in LEVELS:
        raise ValueError(f"未知日志级别: {type}")
    conn.execute(
        "INSERT INTO log (time, type, content) VALUES (?, ?, ?)",
        (datetime.now().strftime(LOG_TIME_FORMAT), level, content),
    )


def select_rows(
    conn: sqlite3.Connection,
    *,
    page: int,
    size: int,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[list[sqlite3.Row], int]:
    """分页取日志，时间倒序。"""
    clause, params = _where(level, keyword, date_from, date_to)
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM log WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {clause} ORDER BY time DESC, id DESC LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def select_all_rows(
    conn: sqlite3.Connection,
    *,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[sqlite3.Row]:
    """导出用：当前筛选条件下的全部日志，不分页（R-048）。"""
    clause, params = _where(level, keyword, date_from, date_to)
    rows = conn.execute(f"{_SELECT_SQL} WHERE {clause} ORDER BY time DESC, id DESC", params)
    return list(rows)


def select_row(conn: sqlite3.Connection, log_id: int) -> sqlite3.Row | None:
    return conn.execute(f"{_SELECT_SQL} WHERE id = ?", (log_id,)).fetchone()


def _where(
    level: str | None,
    keyword: str | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[str, list[Any]]:
    where = sql.Where().equals("type", level).like_any(("content",), keyword)
    if date_from:
        where.add("time >= ?", f"{date_from} 00:00:00")
    if date_to:
        where.add("time <= ?", f"{date_to} 23:59:59")
    return where.build()
