"""作者查询用例：分页列表（含作者类型标签）、统计、下拉选项与详情（R-028 / R-029）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.author.application.errors import AuthorNotFoundError
from se_manager.features.author.domain.models import Author
from se_manager.features.author.infrastructure import repository


def list_page(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    rows, total = repository.list_authors(
        conn,
        keyword=keyword,
        favorite_status_id=favorite_status_id,
        type_id=type_id,
        page=page,
        size=size,
    )
    types = repository.list_types(conn, [int(row["id"]) for row in rows])
    items = [{**dict(row), "types": types.get(int(row["id"]), [])} for row in rows]
    return {"items": items, "total": total, "page": page, "size": size}


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    return repository.stats(conn)


def list_options(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [dict(row) for row in repository.list_options(conn)]


def get_detail(conn: sqlite3.Connection, author_id: int) -> dict[str, Any]:
    row = repository.get_author(conn, author_id)
    if row is None:
        raise AuthorNotFoundError(f"作者不存在: {author_id}")
    types = repository.list_types(conn, [author_id])
    return {**dict(row), "types": types.get(author_id, [])}


def delete_preview(conn: sqlite3.Connection, author_id: int) -> dict[str, Any]:
    row = repository.get_author(conn, author_id)
    if row is None:
        raise AuthorNotFoundError(f"作者不存在: {author_id}")
    counts = repository.delete_preview(conn, author_id)
    return {"author": {"id": author_id, "name": str(row["name"])}, **counts}


def author_from_row(row: sqlite3.Row, type_ids: list[int]) -> Author:
    return Author.from_mapping({**dict(row), "type_ids": type_ids})


def export_rows(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
) -> list[dict[str, Any]]:
    """导出用：作者 + 作者类型标签，不分页（R-051）。"""
    rows = repository.list_all_authors(
        conn,
        keyword=keyword,
        favorite_status_id=favorite_status_id,
        type_id=type_id,
    )
    types = repository.list_types(conn, [int(row["id"]) for row in rows])
    return [{**dict(row), "types": types.get(int(row["id"]), [])} for row in rows]
