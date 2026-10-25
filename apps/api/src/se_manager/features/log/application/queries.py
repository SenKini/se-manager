"""日志查询用例：列表只给摘要，详情给全文（R-048）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.log.application.errors import LogNotFoundError
from se_manager.features.log.infrastructure import repository

SUMMARY_LIMIT = 100


def list_page(
    conn: sqlite3.Connection,
    *,
    page: int = 1,
    size: int = 20,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    rows, total = repository.list_logs(
        conn,
        page=page,
        size=size,
        level=level,
        keyword=keyword,
        date_from=date_from,
        date_to=date_to,
    )
    items = [
        {
            "id": row["id"],
            "time": row["time"],
            "type": row["type"],
            "summary": _summary(str(row["content"])),
        }
        for row in rows
    ]
    return {"items": items, "total": total, "page": page, "size": size}


def export_rows(
    conn: sqlite3.Connection,
    *,
    level: str | None = None,
    keyword: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """导出用：时间/级别/完整内容，顺序与列表一致（R-048）。"""
    return [
        {"time": row["time"], "level": row["type"], "content": row["content"]}
        for row in repository.list_all_logs(
            conn, level=level, keyword=keyword, date_from=date_from, date_to=date_to
        )
    ]


def get_detail(conn: sqlite3.Connection, log_id: int) -> dict[str, Any]:
    row = repository.get_log(conn, log_id)
    if row is None:
        raise LogNotFoundError(f"日志不存在: {log_id}")
    return {"id": row["id"], "time": row["time"], "type": row["type"], "content": row["content"]}


def _summary(content: str) -> str:
    """列表只展示首行（多行日志的排版块标题），超过 SUMMARY_LIMIT 截断。"""
    head = content.splitlines()[0] if content else ""
    if len(head) <= SUMMARY_LIMIT:
        return head
    return head[:SUMMARY_LIMIT] + "…"
