"""资源查询用例：把数据行转成前端 DTO。"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from se_manager.features.resource.application.errors import ResourceNotFoundError
from se_manager.features.resource.domain.models import RESOURCE_TYPE_ROOT_ID
from se_manager.features.resource.infrastructure import repository

COVER_SUFFIXES: dict[str, str] = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}


def list_page(
    conn: sqlite3.Connection,
    *,
    parent_id: int | None = None,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    """分页查询：不带 parent_id 时是一级列表，带 parent_id 时是它的二级条目。"""
    rows, total = repository.list_resources(
        conn,
        parent_id=parent_id,
        type_id=type_id,
        keyword=keyword,
        author_id=author_id,
        correction_id=correction_id,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    )
    items = repository.rows_to_mappings(rows)
    extras = repository.extras_by_resource(conn, [int(row["id"]) for row in rows])
    for item in items:
        item["extras"] = extras.get(int(item["id"]), [])
    return {
        "items": items,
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


def ensure_parent_exists(conn: sqlite3.Connection, parent_id: int) -> None:
    """二级列表的前置检查：父级不存在时 404（R-016）。"""
    if repository.get_resource(conn, parent_id) is None:
        raise ResourceNotFoundError(f"资源不存在: {parent_id}")


def cover_file(conn: sqlite3.Connection, resource_id: int) -> tuple[Path, str]:
    """封面图的绝对路径与媒体类型。

    没有封面、后缀不是图片、文件已不在磁盘上，一律按 404 处理（R-024）：
    前端卡片据此回退首字，不需要区分「没设」与「设了但没了」。
    """
    row = repository.get_resource(conn, resource_id)
    if row is None:
        raise ResourceNotFoundError(f"资源不存在: {resource_id}")
    raw = str(row["cover_path"] or "").strip()
    if not raw:
        raise ResourceNotFoundError("该资源没有封面")
    path = Path(raw)
    media_type = COVER_SUFFIXES.get(path.suffix.lower())
    if media_type is None or not path.is_file():
        raise ResourceNotFoundError(f"封面文件不存在: {raw}")
    return path, media_type


def is_resource_type(conn: sqlite3.Connection, type_id: int) -> bool:
    """该类型是否挂在资源类型大类（根 2）下：一级 201–205 与三级 606 都算。"""
    return repository.type_belongs_to_resources(conn, type_id)


def is_root_resource_type(conn: sqlite3.Connection, type_id: int) -> bool:
    """一级资源类型：父级是资源类型根（2）。"""
    return repository.type_parent_id(conn, type_id) == RESOURCE_TYPE_ROOT_ID


def type_options(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """资源类型（含三级）的 id/key/value/label，供导入导出按中文名或 id 解析。"""
    return [dict(row) for row in repository.list_type_rows(conn)]


def code_index(conn: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """导入用：编号 → 资源行，用于增量更新与父级解析（R-053）。"""
    return {str(row["code"]): dict(row) for row in repository.list_all_resources(conn)}


def export_rows(
    conn: sqlite3.Connection,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict[str, Any]]:
    """导出用：一级 + 二级资源，并带上父编号与扩展值（R-055）。"""
    rows = repository.list_all_resources(
        conn,
        type_id=type_id,
        keyword=keyword,
        author_id=author_id,
        correction_id=correction_id,
        date_from=date_from,
        date_to=date_to,
    )
    codes = {int(row["id"]): str(row["code"]) for row in rows}
    # 按类型筛选导出时父资源可能不在结果里；仍带上父编号，子行才能原样导回。
    missing_parents = {
        int(row["parent_id"])
        for row in rows
        if row["parent_id"] is not None and int(row["parent_id"]) not in codes
    }
    codes.update(repository.codes_by_ids(conn, missing_parents))
    extras = repository.extras_by_resource(conn, [int(row["id"]) for row in rows])
    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        parent_id = item.get("parent_id")
        item["parent_code"] = codes.get(int(parent_id)) if parent_id is not None else None
        item["extras"] = extras.get(int(row["id"]), [])
        items.append(item)
    return items
