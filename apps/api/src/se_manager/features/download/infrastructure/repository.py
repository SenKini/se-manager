"""下载记录仓储：列表筛选、统计与写操作（R-023 / R-025 / R-027）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from se_manager.features.download.domain import models

_SELECT = """
SELECT d.id,
       d.url,
       d.author,
       d.type_id,
       d.date,
       d.unzip_code,
       d.extraction_code,
       d.download_status_id,
       d.remark,
       d.path,
       s.label AS status_label,
       s.key AS status_key,
       t.label AS type_label,
       t.key AS type_key
FROM download_record AS d
LEFT JOIN resource_type AS s ON s.id = d.download_status_id
LEFT JOIN resource_type AS t ON t.id = d.type_id
"""

_ORDER = "ORDER BY d.date IS NULL, d.date DESC, d.id DESC"

_SORT_COLUMNS: dict[str, str] = {
    "url": "d.url",
    "author": "d.author",
    "type": "t.label",
    "date": "d.date",
    "status": "d.download_status_id",
    "path": "d.path",
}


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
) -> tuple[list[dict[str, Any]], int]:
    where, params = _filters(
        keyword=keyword,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from,
        date_to=date_to,
    )
    total_row = conn.execute(
        f"SELECT COUNT(*) AS total FROM download_record AS d{where}", params
    ).fetchone()
    total = int(total_row["total"]) if total_row is not None else 0
    offset = (page - 1) * size
    rows = conn.execute(
        f"{_SELECT}{where} {_order_by(sort_by, sort_order)} LIMIT ? OFFSET ?",
        [*params, size, offset],
    ).fetchall()
    return rows_to_dicts(rows), total


def _order_by(sort_by: str | None, sort_order: str | None) -> str:
    """列头排序：白名单表达式 + 空值置后 + id 兜底。"""
    if sort_by is None:
        return _ORDER
    expression = _SORT_COLUMNS[sort_by]
    direction = "DESC" if sort_order == "desc" else "ASC"
    return (
        f"ORDER BY ({expression} IS NULL) ASC, {expression} COLLATE NOCASE {direction}, "
        f"d.id {direction}"
    )


def list_all_records(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    status_id: int | None = None,
    type_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """导出用：不分页，筛选条件与列表页一致（R-051）。"""
    where, params = _filters(
        keyword=keyword,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from,
        date_to=date_to,
    )
    rows = conn.execute(f"{_SELECT}{where} {_ORDER}", params).fetchall()
    return rows_to_dicts(rows)


def archivable_ids(conn: sqlite3.Connection) -> list[int]:
    """可归档池：状态为 102 且已下载路径在磁盘上存在（R-012 / M5 取用）。"""
    rows = conn.execute(
        "SELECT id, path FROM download_record WHERE download_status_id = ?",
        (models.STATUS_DOWNLOADED,),
    ).fetchall()
    return [int(row["id"]) for row in rows if _path_exists(row["path"])]


def get_record(conn: sqlite3.Connection, record_id: int) -> dict[str, Any] | None:
    row = conn.execute(f"{_SELECT} WHERE d.id = ?", (record_id,)).fetchone()
    return dict(row) if row is not None else None


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT download_status_id, COUNT(*) AS count FROM download_record GROUP BY download_status_id"
    ).fetchall()
    counts = {int(row["download_status_id"]): int(row["count"]) for row in rows}
    return {
        "total": sum(counts.values()),
        "pending": counts.get(models.STATUS_PENDING, 0),
        "downloaded": counts.get(models.STATUS_DOWNLOADED, 0),
        "archived": counts.get(models.STATUS_ARCHIVED, 0),
    }


def insert_record(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    cursor = conn.execute(
        """
        INSERT INTO download_record (
            url, author, type_id, date, unzip_code, extraction_code,
            download_status_id, remark, path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["url"],
            data.get("author"),
            data.get("type_id"),
            data.get("date"),
            data.get("unzip_code"),
            data.get("extraction_code"),
            data["download_status_id"],
            data.get("remark"),
            data.get("path"),
        ),
    )
    return int(cursor.lastrowid or 0)


def update_record(conn: sqlite3.Connection, record_id: int, data: Mapping[str, Any]) -> None:
    if not data:
        return
    columns = ", ".join(f"{name} = ?" for name in data)
    conn.execute(
        f"UPDATE download_record SET {columns} WHERE id = ?",
        [*data.values(), record_id],
    )


def delete_records(conn: sqlite3.Connection, ids: Iterable[int]) -> list[int]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        return []
    placeholders = ", ".join("?" for _ in wanted)
    rows = conn.execute(
        f"SELECT id, url FROM download_record WHERE id IN ({placeholders})", wanted
    ).fetchall()
    found = [int(row["id"]) for row in rows]
    if found:
        conn.execute(
            f"DELETE FROM download_record WHERE id IN ({', '.join('?' for _ in found)})",
            found,
        )
    return found


def type_labels(conn: sqlite3.Connection, type_ids: Sequence[int]) -> dict[int, str]:
    if not type_ids:
        return {}
    placeholders = ", ".join("?" for _ in type_ids)
    rows = conn.execute(
        f"SELECT id, label FROM resource_type WHERE id IN ({placeholders})",
        list(type_ids),
    ).fetchall()
    return {int(row["id"]): str(row["label"]) for row in rows}


def resource_type_row(conn: sqlite3.Connection, type_id: int) -> sqlite3.Row | None:
    row = conn.execute(
        "SELECT id, parent_id, label FROM resource_type WHERE id = ?", (type_id,)
    ).fetchone()
    return row if row is not None else None


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def _filters(
    *,
    keyword: str | None,
    status_id: int | None,
    type_id: int | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if keyword:
        clauses.append("(d.url LIKE ? OR d.author LIKE ?)")
        pattern = f"%{keyword}%"
        params.extend([pattern, pattern])
    if status_id is not None:
        clauses.append("d.download_status_id = ?")
        params.append(status_id)
    if type_id is not None:
        clauses.append("d.type_id = ?")
        params.append(type_id)
    if date_from:
        clauses.append("d.date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("d.date <= ?")
        params.append(date_to)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return where, params


def _path_exists(value: object) -> bool:
    if value is None or value == "":
        return False
    return Path(str(value)).exists()
