"""作者仓储：列表、详情、写入与级联删除用的统计。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, cast

_ORDER_FIELD = "a.name"

_AUTHOR_SQL = """
    SELECT a.*,
           s.label AS favorite_status_label,
           s.key   AS favorite_status_key
      FROM author a
      LEFT JOIN resource_type s ON s.id = a.favorite_status_id
"""


def list_authors(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    clause, params = _where(keyword, favorite_status_id, type_id)
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM author a WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_AUTHOR_SQL} WHERE {clause} ORDER BY {_ORDER_FIELD} COLLATE NOCASE ASC, a.id ASC "
        "LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def list_all_authors(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
) -> list[sqlite3.Row]:
    """导出用：不分页，筛选条件与列表页一致（R-051）。"""
    clause, params = _where(keyword, favorite_status_id, type_id)
    rows = conn.execute(
        f"{_AUTHOR_SQL} WHERE {clause} ORDER BY {_ORDER_FIELD} COLLATE NOCASE ASC, a.id ASC",
        params,
    ).fetchall()
    return list(rows)


def get_author(conn: sqlite3.Connection, author_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_AUTHOR_SQL} WHERE a.id = ?", (author_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def list_types(
    conn: sqlite3.Connection, author_ids: Iterable[int]
) -> dict[int, list[dict[str, Any]]]:
    """一次取回多个作者的作者类型标签，避免逐行查询。"""
    ids = list(dict.fromkeys(author_ids))
    if not ids:
        return {}
    placeholders = ", ".join("?" for _ in ids)
    rows = conn.execute(
        f"""
        SELECT at.author_id, t.id, t.key, t.label
          FROM author_type at
          JOIN resource_type t ON t.id = at.type_id
         WHERE at.author_id IN ({placeholders})
         ORDER BY t.id
        """,
        ids,
    ).fetchall()
    grouped: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(int(row["author_id"]), []).append(dict(row))
    return grouped


def list_options(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """资源表单等处的作者下拉：只取 id 与名称。"""
    return list(conn.execute("SELECT id, name FROM author ORDER BY name COLLATE NOCASE ASC, id"))


def insert_author(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    cursor = conn.execute(
        "INSERT INTO author (name, favorite_status_id, deadline, remark) VALUES (?, ?, ?, ?)",
        (
            data["name"],
            data.get("favorite_status_id"),
            data.get("deadline"),
            data.get("remark"),
        ),
    )
    return int(cursor.lastrowid or 0)


def update_author(conn: sqlite3.Connection, author_id: int, data: Mapping[str, Any]) -> None:
    fields = ("name", "favorite_status_id", "deadline", "remark")
    columns = [name for name in fields if name in data]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    conn.execute(
        f"UPDATE author SET {assignments} WHERE id = ?",
        (*[data[name] for name in columns], author_id),
    )


def replace_types(conn: sqlite3.Connection, author_id: int, type_ids: Sequence[int]) -> None:
    conn.execute("DELETE FROM author_type WHERE author_id = ?", (author_id,))
    if type_ids:
        conn.executemany(
            "INSERT INTO author_type (author_id, type_id) VALUES (?, ?)",
            [(author_id, type_id) for type_id in type_ids],
        )


def resource_type_row(conn: sqlite3.Connection, type_id: int) -> sqlite3.Row | None:
    row = conn.execute(
        "SELECT id, parent_id, key, label FROM resource_type WHERE id = ?", (type_id,)
    )
    return cast("sqlite3.Row | None", row.fetchone())


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    """列表顶部统计：完全收藏 / 部分收藏 / 未知 / 合计（R-028）。"""
    counts = {"complete": 0, "partial": 0, "unknown": 0, "untagged": 0}
    rows = conn.execute(
        "SELECT favorite_status_id, COUNT(*) AS total FROM author GROUP BY favorite_status_id"
    ).fetchall()
    for row in rows:
        status = row["favorite_status_id"]
        total = int(row["total"])
        if status == 601:
            counts["complete"] = total
        elif status == 602:
            counts["partial"] = total
        elif status == 603:
            counts["unknown"] = total
        else:
            counts["untagged"] += total
    total_row = conn.execute("SELECT COUNT(*) AS total FROM author").fetchone()
    return {"total": int(total_row["total"]), **counts}


def delete_preview(conn: sqlite3.Connection, author_id: int) -> dict[str, int]:
    """删除确认对话框的数字：一级资源、二级资源、作者类型。"""
    root_row = conn.execute(
        "SELECT COUNT(*) AS total FROM resource WHERE author_id = ? AND parent_id IS NULL",
        (author_id,),
    ).fetchone()
    child_row = conn.execute(
        """
        SELECT COUNT(*) AS total
          FROM resource
         WHERE parent_id IN (SELECT id FROM resource WHERE author_id = ?)
        """,
        (author_id,),
    ).fetchone()
    type_row = conn.execute(
        "SELECT COUNT(*) AS total FROM author_type WHERE author_id = ?", (author_id,)
    ).fetchone()
    return {
        "root_resources": int(root_row["total"]),
        "child_resources": int(child_row["total"]),
        "types": int(type_row["total"]),
    }


def delete_author(conn: sqlite3.Connection, author_id: int) -> dict[str, int]:
    """先删扩展值与二级资源，再删一级资源、作者类型与作者（R-030）。"""
    root_ids = [
        int(row["id"])
        for row in conn.execute(
            "SELECT id FROM resource WHERE author_id = ? AND parent_id IS NULL", (author_id,)
        )
    ]
    counts = {"root_resources": 0, "child_resources": 0, "types": 0}
    if root_ids:
        placeholders = ", ".join("?" for _ in root_ids)
        child_ids = [
            int(row["id"])
            for row in conn.execute(
                "SELECT id FROM resource WHERE parent_id IN (SELECT id FROM resource"
                " WHERE author_id = ?)",
                (author_id,),
            )
        ]
        counts["root_resources"] = len(root_ids)
        counts["child_resources"] = len(child_ids)
        all_ids = [*root_ids, *child_ids]
        extras_placeholders = ", ".join("?" for _ in all_ids)
        conn.execute(
            f"DELETE FROM resource_extra WHERE resource_id IN ({extras_placeholders})", all_ids
        )
        if child_ids:
            child_placeholders = ", ".join("?" for _ in child_ids)
            conn.execute(f"DELETE FROM resource WHERE id IN ({child_placeholders})", child_ids)
        conn.execute(f"DELETE FROM resource WHERE id IN ({placeholders})", root_ids)
    type_cursor = conn.execute("DELETE FROM author_type WHERE author_id = ?", (author_id,))
    counts["types"] = int(type_cursor.rowcount or 0)
    conn.execute("DELETE FROM author WHERE id = ?", (author_id,))
    return counts


def rows_to_mappings(rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def _where(
    keyword: str | None, favorite_status_id: int | None, type_id: int | None
) -> tuple[str, list[Any]]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if keyword:
        clauses.append("a.name LIKE ?")
        params.append(f"%{keyword}%")
    if favorite_status_id is not None:
        clauses.append("a.favorite_status_id = ?")
        params.append(favorite_status_id)
    if type_id is not None:
        clauses.append(
            "EXISTS (SELECT 1 FROM author_type at WHERE at.author_id = a.id AND at.type_id = ?)"
        )
        params.append(type_id)
    return " AND ".join(clauses), params
