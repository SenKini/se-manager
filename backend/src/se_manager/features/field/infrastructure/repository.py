"""字段仓储：字段定义与扩展值的读写、存量值冲突扫描。SQL 只出现在这一层。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence
from typing import Any, cast

_SELECT_SQL = "SELECT id, type_id, key, label, type, sort_order FROM resource_type_field"

_TREE_TYPES_SQL = """
    WITH RECURSIVE tree(id) AS (
        SELECT id FROM resource_type WHERE parent_id = ?
        UNION ALL
        SELECT t.id FROM resource_type t JOIN tree ON t.parent_id = tree.id
    )
"""


def list_fields(conn: sqlite3.Connection, type_id: int) -> list[sqlite3.Row]:
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE type_id = ? ORDER BY sort_order, id",
        (type_id,),
    ).fetchall()
    return list(rows)


def list_groups(conn: sqlite3.Connection, root_id: int) -> list[sqlite3.Row]:
    rows = conn.execute(
        f"""
        {_TREE_TYPES_SQL}
        SELECT t.id, t.key, t.label, t.parent_id,
               (SELECT COUNT(*) FROM resource_type_field f WHERE f.type_id = t.id) AS field_count
          FROM tree
          JOIN resource_type t ON t.id = tree.id
         ORDER BY t.id
        """,
        (root_id,),
    ).fetchall()
    return list(rows)


def list_all(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    rows = conn.execute(f"{_SELECT_SQL} ORDER BY type_id, sort_order, id").fetchall()
    return list(rows)


def get_type(conn: sqlite3.Connection, type_id: int) -> sqlite3.Row | None:
    row = conn.execute(
        "SELECT id, key, label FROM resource_type WHERE id = ?", (type_id,)
    ).fetchone()
    return cast("sqlite3.Row | None", row)


def get_field(conn: sqlite3.Connection, field_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_SELECT_SQL} WHERE id = ?", (field_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def find_key(
    conn: sqlite3.Connection, type_id: int, key: str, *, exclude_id: int | None = None
) -> sqlite3.Row | None:
    row = conn.execute(
        f"{_SELECT_SQL} WHERE type_id = ? AND key = ? AND id != ?",
        (type_id, key, exclude_id if exclude_id is not None else -1),
    ).fetchone()
    return cast("sqlite3.Row | None", row)


def insert_field(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
    cursor = conn.execute(
        "INSERT INTO resource_type_field (type_id, key, label, type, sort_order) "
        "VALUES (?, ?, ?, ?, ?)",
        (data["type_id"], data["key"], data["label"], data["type"], data["sort_order"]),
    )
    return int(cursor.lastrowid or 0)


def update_field(conn: sqlite3.Connection, field_id: int, data: dict[str, Any]) -> None:
    columns = list(data)
    assignments = ", ".join(f"{column} = ?" for column in columns)
    conn.execute(
        f"UPDATE resource_type_field SET {assignments} WHERE id = ?",
        (*[data[column] for column in columns], field_id),
    )


def delete_fields(conn: sqlite3.Connection, ids: Iterable[int]) -> int:
    wanted = [(item_id,) for item_id in ids]
    cursor = conn.executemany("DELETE FROM resource_type_field WHERE id = ?", wanted)
    return cursor.rowcount if cursor.rowcount > 0 else len(wanted)


def extra_value_count(conn: sqlite3.Connection, field_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS total FROM resource_extra WHERE field_id = ? AND value IS NOT NULL",
        (field_id,),
    ).fetchone()
    return int(row["total"])


def value_rows(conn: sqlite3.Connection, field_id: int) -> list[sqlite3.Row]:
    rows = conn.execute(
        "SELECT e.resource_id, e.value, r.code, r.title FROM resource_extra e "
        "JOIN resource r ON r.id = e.resource_id "
        "WHERE e.field_id = ? AND e.value IS NOT NULL AND e.value != '' "
        "ORDER BY e.resource_id",
        (field_id,),
    ).fetchall()
    return list(rows)


def ancestor_chain(conn: sqlite3.Connection, type_id: int) -> list[int]:
    """返回资源类型的祖先链（不含自身，由近到远）。"""
    chain: list[int] = []
    current: int | None = type_id
    while current is not None:
        row = conn.execute(
            "SELECT parent_id FROM resource_type WHERE id = ?", (current,)
        ).fetchone()
        if row is None:
            break
        parent = row["parent_id"]
        current = None if parent is None else int(parent)
        if current is not None:
            chain.append(current)
    return chain


def type_exists(conn: sqlite3.Connection, type_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    return row is not None


def is_root_type(conn: sqlite3.Connection, type_id: int) -> bool:
    row = conn.execute("SELECT parent_id FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    return row is not None and row["parent_id"] is None


def descendants(conn: sqlite3.Connection, type_id: int) -> Sequence[sqlite3.Row]:
    rows = conn.execute(
        f"{_TREE_TYPES_SQL} SELECT tree.id FROM tree",
        (type_id,),
    ).fetchall()
    return list(rows)
