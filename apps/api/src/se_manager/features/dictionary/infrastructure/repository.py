"""字典仓储：resource_type 表的读写与引用计数（R-039 / R-041）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any, cast

_SELECT_SQL = "SELECT id, parent_id, key, value, label FROM resource_type"
_WRITABLE_FIELDS: tuple[str, ...] = ("parent_id", "key", "value", "label")


def list_all(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """整棵树一次取出（种子 + 自定义，量级百行），按 id 升序（R-040 不提供排序）。"""
    rows = conn.execute(f"{_SELECT_SQL} ORDER BY id").fetchall()
    return list(rows)


def list_children(conn: sqlite3.Connection, parent_id: int) -> list[sqlite3.Row]:
    rows = conn.execute(f"{_SELECT_SQL} WHERE parent_id = ? ORDER BY id", (parent_id,)).fetchall()
    return list(rows)


def get_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_SELECT_SQL} WHERE id = ?", (item_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def find_key(
    conn: sqlite3.Connection, parent_id: int, key: str, *, exclude_id: int | None = None
) -> sqlite3.Row | None:
    """同父级内 key 唯一（种子数据没有该唯一索引，靠用例保证）。"""
    row = conn.execute(
        f"{_SELECT_SQL} WHERE parent_id = ? AND key = ? AND id <> ?",
        (parent_id, key, exclude_id if exclude_id is not None else -1),
    ).fetchone()
    return cast("sqlite3.Row | None", row)


def insert_item(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    columns = [name for name in _WRITABLE_FIELDS if name in data]
    placeholders = ", ".join("?" for _ in columns)
    cursor = conn.execute(
        f"INSERT INTO resource_type ({', '.join(columns)}) VALUES ({placeholders})",
        [data[name] for name in columns],
    )
    return int(cursor.lastrowid or 0)


def update_item(conn: sqlite3.Connection, item_id: int, data: Mapping[str, Any]) -> None:
    columns = [name for name in _WRITABLE_FIELDS if name in data]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    conn.execute(
        f"UPDATE resource_type SET {assignments} WHERE id = ?",
        (*[data[name] for name in columns], item_id),
    )


def delete_items(conn: sqlite3.Connection, ids: Sequence[int]) -> None:
    conn.executemany("DELETE FROM resource_type WHERE id = ?", [(item_id,) for item_id in ids])


def reference_counts(conn: sqlite3.Connection, item_id: int) -> dict[str, int]:
    """被引用的处数；键是给用户看的中文来源名（R-041）。"""
    queries = {
        "资源": "SELECT COUNT(*) AS n FROM resource WHERE type_id = ? OR correction_id = ?",
        "目录配置": "SELECT COUNT(*) AS n FROM config WHERE type_id = ?",
        "下载记录": "SELECT COUNT(*) AS n FROM download_record WHERE type_id = ?",
        "作者类型": "SELECT COUNT(*) AS n FROM author_type WHERE type_id = ?",
        "扩展字段定义": "SELECT COUNT(*) AS n FROM resource_type_field WHERE type_id = ?",
    }
    counts: dict[str, int] = {}
    for label, sql in queries.items():
        params: tuple[int, ...] = (item_id, item_id) if sql.count("?") == 2 else (item_id,)
        counts[label] = int(conn.execute(sql, params).fetchone()["n"])
    counts["子级字典项"] = int(
        conn.execute(
            "SELECT COUNT(*) AS n FROM resource_type WHERE parent_id = ?", (item_id,)
        ).fetchone()["n"]
    )
    return counts


def rows_to_mappings(rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]
