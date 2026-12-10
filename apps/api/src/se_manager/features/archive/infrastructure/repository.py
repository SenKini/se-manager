"""归档仓储：跨模块只读查询。SQL 集中在这里。"""

from __future__ import annotations

import sqlite3
from typing import Any, cast


def get_resource(conn: sqlite3.Connection, resource_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM resource WHERE id = ?", (resource_id,)).fetchone()
    return None if row is None else dict(cast("sqlite3.Row", row))


def list_root_ids_by_authors(conn: sqlite3.Connection, author_ids: list[int]) -> list[int]:
    """覆盖归档用：这些作者名下的一级资源 id。"""
    if not author_ids:
        return []
    placeholders = ",".join("?" * len(author_ids))
    rows = conn.execute(
        f"SELECT id FROM resource WHERE parent_id IS NULL AND author_id IN ({placeholders}) "
        "ORDER BY id",
        author_ids,
    ).fetchall()
    return [int(row["id"]) for row in rows]


def author_names(conn: sqlite3.Connection, author_ids: list[int]) -> list[str]:
    if not author_ids:
        return []
    placeholders = ",".join("?" * len(author_ids))
    rows = conn.execute(
        f"SELECT name FROM author WHERE id IN ({placeholders}) ORDER BY name",
        author_ids,
    ).fetchall()
    return [str(row["name"]) for row in rows]


def list_children(conn: sqlite3.Connection, parent_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM resource WHERE parent_id = ? ORDER BY id",
        (parent_id,),
    ).fetchall()
    return [dict(row) for row in rows]
