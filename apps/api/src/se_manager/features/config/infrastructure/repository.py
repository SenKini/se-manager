"""目录配置仓储：列表、主目录事务与批量删除。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any, cast

_CONFIG_SQL = """
    SELECT c.*,
           t.label AS type_label,
           t.key   AS type_key
      FROM config c
      LEFT JOIN resource_type t ON t.id = c.type_id
"""


def list_configs(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    type_id: int | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    clause, params = _where(keyword, type_id)
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM config c WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_CONFIG_SQL} WHERE {clause} ORDER BY c.type_id, c.path COLLATE NOCASE LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def get_config(conn: sqlite3.Connection, config_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_CONFIG_SQL} WHERE c.id = ?", (config_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def get_main_config(conn: sqlite3.Connection, type_id: int) -> sqlite3.Row | None:
    row = conn.execute(
        f"{_CONFIG_SQL} WHERE c.type_id = ? AND c.is_main = 1 ORDER BY c.id LIMIT 1",
        (type_id,),
    ).fetchone()
    return cast("sqlite3.Row | None", row)


def insert_config(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    cursor = conn.execute(
        "INSERT INTO config (path, type_id, is_main) VALUES (?, ?, ?)",
        (data["path"], data["type_id"], 1 if data.get("is_main") else 0),
    )
    return int(cursor.lastrowid or 0)


def update_config(conn: sqlite3.Connection, config_id: int, data: Mapping[str, Any]) -> None:
    fields = ("path", "type_id", "is_main")
    columns = [name for name in fields if name in data]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    values = [_value(name, data[name]) for name in columns]
    conn.execute(f"UPDATE config SET {assignments} WHERE id = ?", (*values, config_id))


def _value(name: str, value: object) -> object:
    if name == "is_main":
        return 1 if value else 0
    return value


def set_main(conn: sqlite3.Connection, config_id: int, type_id: int) -> None:
    """同一类型的主目录唯一：先清旧主目录，再设置新主目录。"""
    conn.execute("UPDATE config SET is_main = 0 WHERE type_id = ? AND is_main = 1", (type_id,))
    conn.execute("UPDATE config SET is_main = 1 WHERE id = ?", (config_id,))


def clear_main(conn: sqlite3.Connection, config_id: int) -> None:
    conn.execute("UPDATE config SET is_main = 0 WHERE id = ?", (config_id,))


def delete_configs(conn: sqlite3.Connection, ids: Sequence[int]) -> None:
    placeholders = ", ".join("?" for _ in ids)
    conn.execute(f"DELETE FROM config WHERE id IN ({placeholders})", list(ids))


def stats(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT c.type_id, t.label AS type_label, COUNT(*) AS total,
               SUM(CASE WHEN c.is_main = 1 THEN 1 ELSE 0 END) AS main_total
          FROM config c
          LEFT JOIN resource_type t ON t.id = c.type_id
         GROUP BY c.type_id, t.label
         ORDER BY c.type_id
        """
    ).fetchall()
    return [dict(row) for row in rows]


def _where(keyword: str | None, type_id: int | None) -> tuple[str, list[Any]]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if keyword:
        clauses.append("c.path LIKE ?")
        params.append(f"%{keyword}%")
    if type_id is not None:
        clauses.append("c.type_id = ?")
        params.append(type_id)
    return " AND ".join(clauses), params
