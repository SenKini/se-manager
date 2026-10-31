"""下载记录读用例：列表筛选、统计与详情（R-025）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.download.application.errors import DownloadNotFoundError
from se_manager.features.download.infrastructure import repository


def list_records(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    status_id: int | None = None,
    type_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    items, total = repository.list_records(
        conn,
        keyword=(keyword or "").strip() or None,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from or None,
        date_to=date_to or None,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    )
    return {"items": items, "total": total, "page": page, "size": size}


def get_detail(conn: sqlite3.Connection, record_id: int) -> dict[str, Any]:
    row = repository.get_record(conn, record_id)
    if row is None:
        raise DownloadNotFoundError(record_id)
    return row


def get_stats(conn: sqlite3.Connection) -> dict[str, int]:
    return repository.stats(conn)


def list_archivable(conn: sqlite3.Connection) -> dict[str, Any]:
    ids = repository.archivable_ids(conn)
    items = [item for item in (repository.get_record(conn, i) for i in ids) if item is not None]
    return {"items": items, "total": len(items)}


def export_rows(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    status_id: int | None = None,
    type_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """导出用：完整字段（含类型/状态标签），不分页（R-051）。"""
    return repository.list_all_records(
        conn,
        keyword=(keyword or "").strip() or None,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from or None,
        date_to=date_to or None,
    )
