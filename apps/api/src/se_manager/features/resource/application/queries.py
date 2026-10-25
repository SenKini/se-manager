"""资源查询用例：把数据行转成前端 DTO。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.resource.application.errors import ResourceNotFoundError
from se_manager.features.resource.infrastructure import repository


def list_page(
    conn: sqlite3.Connection,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    rows, total = repository.list_resources(
        conn, type_id=type_id, keyword=keyword, page=page, size=size
    )
    return {
        "items": repository.rows_to_mappings(rows),
        "total": total,
        "page": page,
        "size": size,
    }


def get_detail(conn: sqlite3.Connection, resource_id: int) -> dict[str, Any]:
    row = repository.get_resource(conn, resource_id)
    if row is None:
        raise ResourceNotFoundError(f"资源不存在: {resource_id}")
    return dict(row)


def list_types(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return repository.rows_to_mappings(repository.list_resource_types(conn))


def list_fields(conn: sqlite3.Connection, type_id: int) -> list[dict[str, Any]]:
    return repository.rows_to_mappings(repository.list_field_definitions(conn, type_id))
