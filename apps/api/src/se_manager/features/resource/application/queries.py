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
    detail = dict(row)
    detail["extras"] = repository.list_extras(conn, resource_id)
    return detail


def list_children(conn: sqlite3.Connection, parent_id: int) -> dict[str, Any]:
    """一级资源下的二级条目；父级不存在时 404（R-016）。"""
    parent = repository.get_resource(conn, parent_id)
    if parent is None:
        raise ResourceNotFoundError(f"资源不存在: {parent_id}")
    rows = repository.list_children(conn, parent_id)
    return {"items": repository.rows_to_mappings(rows), "total": len(rows)}
