"""归档仓储：跨模块只读查询与下载状态更新。SQL 集中在这里。"""

from __future__ import annotations

import sqlite3
from typing import Any, cast


def get_download_record(conn: sqlite3.Connection, record_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM download_record WHERE id = ?", (record_id,)).fetchone()
    return None if row is None else dict(cast("sqlite3.Row", row))


def update_download_status(conn: sqlite3.Connection, record_id: int, status_id: int) -> None:
    conn.execute(
        "UPDATE download_record SET download_status_id = ? WHERE id = ?",
        (status_id, record_id),
    )


def get_resource(conn: sqlite3.Connection, resource_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM resource WHERE id = ?", (resource_id,)).fetchone()
    return None if row is None else dict(cast("sqlite3.Row", row))


def list_children(conn: sqlite3.Connection, parent_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM resource WHERE parent_id = ? ORDER BY id",
        (parent_id,),
    ).fetchall()
    return [dict(row) for row in rows]
