"""资源仓储：列表、读取、插入、更新。SQL 集中在这里，其它层不写 SQL。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from typing import Any, cast

from se_manager.features.resource.domain.models import RESOURCE_TYPE_ROOT_ID

WRITABLE_FIELDS: tuple[str, ...] = (
    "code",
    "title",
    "alias",
    "cover_path",
    "type_id",
    "author_id",
    "correction_id",
    "parent_id",
    "level",
    "date",
    "file_path",
    "file_type_id",
    "remark",
)

_SELECT_SQL = """
    SELECT r.*,
           t.key   AS type_key,
           t.label AS type_label,
           a.name  AS author_name,
           c.label AS correction_label
      FROM resource r
      LEFT JOIN resource_type t ON t.id = r.type_id
      LEFT JOIN author a ON a.id = r.author_id
      LEFT JOIN resource_type c ON c.id = r.correction_id
"""


def list_resources(
    conn: sqlite3.Connection,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[sqlite3.Row], int]:
    """分页列出资源。只返回一级资源（R-014）。

    ORDER BY date DESC, id DESC：日期为空的行自然排在最后，再按录入顺序倒序。
    """
    clause, params = _where(
        type_id=type_id, keyword=keyword, author_id=author_id, date_from=date_from, date_to=date_to
    )
    total_row = conn.execute(f"SELECT COUNT(*) AS total FROM resource r WHERE {clause}", params)
    total = int(total_row.fetchone()["total"])
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {clause} ORDER BY r.date DESC, r.id DESC LIMIT ? OFFSET ?",
        (*params, size, (page - 1) * size),
    ).fetchall()
    return list(rows), total


def list_children(conn: sqlite3.Connection, parent_id: int) -> list[sqlite3.Row]:
    """一级资源下的二级条目（R-016 / R-020）。"""
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE r.parent_id = ? ORDER BY r.id",
        (parent_id,),
    ).fetchall()
    return list(rows)


def first_child_type_id(conn: sqlite3.Connection, parent_type_id: int) -> int | None:
    """上级类型下的第一个二级类型（如 203 动画 → 606 剧集），没有则返回 None。"""
    row = conn.execute(
        "SELECT id FROM resource_type WHERE parent_id = ? ORDER BY id LIMIT 1",
        (parent_type_id,),
    ).fetchone()
    return None if row is None else int(row["id"])


def get_resource(conn: sqlite3.Connection, resource_id: int) -> sqlite3.Row | None:
    row = conn.execute(f"{_SELECT_SQL} WHERE r.id = ?", (resource_id,)).fetchone()
    return cast("sqlite3.Row | None", row)


def insert_resource(conn: sqlite3.Connection, data: Mapping[str, Any]) -> int:
    columns = [name for name in WRITABLE_FIELDS if name in data]
    placeholders = ", ".join("?" for _ in columns)
    cursor = conn.execute(
        f"INSERT INTO resource ({', '.join(columns)}) VALUES ({placeholders})",
        [data[name] for name in columns],
    )
    return int(cursor.lastrowid or 0)


def update_resource(conn: sqlite3.Connection, resource_id: int, data: Mapping[str, Any]) -> None:
    columns = [name for name in WRITABLE_FIELDS if name in data]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    conn.execute(
        f"UPDATE resource SET {assignments} WHERE id = ?",
        (*[data[name] for name in columns], resource_id),
    )


_EXTRA_SELECT = """
    SELECT e.field_id, e.value,
           f.key   AS field_key,
           f.label AS field_label,
           f.type  AS field_type
      FROM resource_extra e
      JOIN resource_type_field f ON f.id = e.field_id
     WHERE e.resource_id = ?
     ORDER BY f.sort_order, f.id
"""


def list_extras(conn: sqlite3.Connection, resource_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(_EXTRA_SELECT, (resource_id,)).fetchall()
    return [dict(row) for row in rows]


def replace_extras(
    conn: sqlite3.Connection, resource_id: int, values: Mapping[int, str | None]
) -> None:
    """整体替换某资源的扩展值：先清空再写入非空值。"""
    conn.execute("DELETE FROM resource_extra WHERE resource_id = ?", (resource_id,))
    rows = [
        (resource_id, field_id, value) for field_id, value in values.items() if value is not None
    ]
    if rows:
        conn.executemany(
            "INSERT INTO resource_extra (resource_id, field_id, value) VALUES (?, ?, ?)", rows
        )


def delete_extras(conn: sqlite3.Connection, resource_ids: Sequence[int]) -> None:
    if not resource_ids:
        return
    conn.executemany(
        "DELETE FROM resource_extra WHERE resource_id = ?",
        [(resource_id,) for resource_id in resource_ids],
    )


def delete_resources(conn: sqlite3.Connection, resource_ids: Sequence[int]) -> None:
    if not resource_ids:
        return
    conn.executemany(
        "DELETE FROM resource WHERE id = ?",
        [(resource_id,) for resource_id in resource_ids],
    )


def _where(
    *,
    type_id: int | None,
    keyword: str | None,
    author_id: int | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[str, list[Any]]:
    clauses = ["r.parent_id IS NULL", "r.level = 0"]
    params: list[Any] = []
    if type_id is not None:
        clauses.append("r.type_id = ?")
        params.append(type_id)
    if author_id is not None:
        clauses.append("r.author_id = ?")
        params.append(author_id)
    if keyword:
        clauses.append("(r.title LIKE ? OR r.alias LIKE ? OR r.code LIKE ?)")
        params.extend([f"%{keyword}%"] * 3)
    if date_from:
        clauses.append("r.date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("r.date <= ?")
        params.append(date_to)
    return " AND ".join(clauses), params


def list_type_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """资源类型树（挂在大类 2 下的全部层级），供导入导出按 label 解析。"""
    rows = conn.execute(
        """
        WITH RECURSIVE chain(id, parent_id) AS (
            SELECT id, parent_id FROM resource_type WHERE id = ?
            UNION ALL
            SELECT t.id, t.parent_id FROM resource_type t JOIN chain ON t.parent_id = chain.id
        )
        SELECT rt.id, rt.parent_id, rt.key, rt.label
          FROM resource_type rt
          JOIN chain ON chain.id = rt.id
         WHERE rt.id != ?
         ORDER BY rt.id
        """,
        (RESOURCE_TYPE_ROOT_ID, RESOURCE_TYPE_ROOT_ID),
    ).fetchall()
    return list(rows)


def list_all_resources(
    conn: sqlite3.Connection,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[sqlite3.Row]:
    """导出用：一级与二级全部资源，筛选条件与列表页一致。"""
    clauses = ["1 = 1"]
    params: list[Any] = []
    if type_id is not None:
        clauses.append("r.type_id = ?")
        params.append(type_id)
    if author_id is not None:
        clauses.append("r.author_id = ?")
        params.append(author_id)
    if keyword:
        clauses.append("(r.title LIKE ? OR r.alias LIKE ? OR r.code LIKE ?)")
        params.extend([f"%{keyword}%"] * 3)
    if date_from:
        clauses.append("r.date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("r.date <= ?")
        params.append(date_to)
    rows = conn.execute(
        f"{_SELECT_SQL} WHERE {' AND '.join(clauses)} ORDER BY r.id",
        params,
    ).fetchall()
    return list(rows)


def extras_by_resource(
    conn: sqlite3.Connection, resource_ids: Sequence[int]
) -> dict[int, list[dict[str, Any]]]:
    """一次取回多个资源的扩展值，按 sort_order 排序。"""
    ids = list(dict.fromkeys(resource_ids))
    if not ids:
        return {}
    placeholders = ", ".join("?" for _ in ids)
    rows = conn.execute(
        f"""
        SELECT e.resource_id, e.field_id, e.value,
               f.key   AS field_key,
               f.label AS field_label,
               f.type  AS field_type
          FROM resource_extra e
          JOIN resource_type_field f ON f.id = e.field_id
         WHERE e.resource_id IN ({placeholders})
         ORDER BY f.sort_order, f.id
        """,
        ids,
    ).fetchall()
    grouped: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(int(row["resource_id"]), []).append(dict(row))
    return grouped


def rows_to_mappings(rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def type_parent_id(conn: sqlite3.Connection, type_id: int) -> int | None:
    """返回资源类型的父级 id（一级类型 201–205 的父级是 2，三级 606 的父级是 203）。"""
    row = conn.execute("SELECT parent_id FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    if row is None:
        return None
    value = row["parent_id"]
    return None if value is None else int(value)


def type_belongs_to_resources(conn: sqlite3.Connection, type_id: int) -> bool:
    """沿 parent_id 向上找，判断该类型是否挂在资源类型大类下。"""
    row = conn.execute(
        """
        WITH RECURSIVE chain(id, parent_id) AS (
            SELECT id, parent_id FROM resource_type WHERE id = ?
            UNION ALL
            SELECT t.id, t.parent_id FROM resource_type t JOIN chain ON t.id = chain.parent_id
        )
        SELECT 1 AS ok FROM chain WHERE id = ?
        """,
        (type_id, RESOURCE_TYPE_ROOT_ID),
    ).fetchone()
    return row is not None
