"""导出与模板：四类表格转成 xlsx（R-051 / R-052 / R-055）。"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from se_manager.features.author.application import queries as author_queries
from se_manager.features.download.application import queries as download_queries
from se_manager.features.impexp.application import layout
from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.domain import models
from se_manager.features.resource.application import queries as resource_queries


def export_file(
    conn: sqlite3.Connection,
    kind: str,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    status_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[bytes, str]:
    rows, extra_labels = export_table(
        conn,
        kind,
        type_id=type_id,
        keyword=keyword,
        author_id=author_id,
        correction_id=correction_id,
        status_id=status_id,
        date_from=date_from,
        date_to=date_to,
    )
    content = layout.sheet_bytes(
        kind,
        rows,
        lookups_obj=lookup_module.build(conn),
        extra_labels=extra_labels,
    )
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return content, f"{kind}_{stamp}.xlsx"


def export_table(
    conn: sqlite3.Connection,
    kind: str,
    *,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    status_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[list[list[object]], list[str]]:
    """返回（数据行，扩展列标签）；表头由列定义统一生成。"""
    if kind == models.KIND_RESOURCE:
        return _resource_table(
            conn,
            type_id=type_id,
            keyword=keyword,
            author_id=author_id,
            correction_id=correction_id,
            date_from=date_from,
            date_to=date_to,
        )
    if kind == models.KIND_DOWNLOAD:
        return _download_table(
            conn,
            type_id=type_id,
            keyword=keyword,
            status_id=status_id,
            date_from=date_from,
            date_to=date_to,
        )
    if kind == models.KIND_AUTHOR:
        return _author_table(conn, keyword=keyword, status_id=status_id, type_id=type_id)
    raise models.ImportValidationError(f"不支持的导出类型：{kind}")


def template_file(conn: sqlite3.Connection, kind: str) -> tuple[bytes, str]:
    content = layout.sheet_bytes(
        kind,
        [],
        lookups_obj=lookup_module.build(conn),
        notes=True,
    )
    stamp = datetime.now().strftime("%Y%m%d")
    return content, f"{kind}_template_{stamp}.xlsx"


def _resource_table(
    conn: sqlite3.Connection,
    *,
    type_id: int | None,
    keyword: str | None,
    author_id: int | None,
    correction_id: int | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[list[list[object]], list[str]]:
    items = resource_queries.export_rows(
        conn,
        type_id=type_id,
        keyword=keyword,
        author_id=author_id,
        correction_id=correction_id,
        date_from=date_from,
        date_to=date_to,
    )
    extra_labels = list(
        dict.fromkeys(str(extra["field_label"]) for item in items for extra in item["extras"])
    )
    rows: list[list[object]] = []
    for item in items:
        values = {
            "code": item["code"],
            "title": item["title"],
            "alias": item["alias"],
            "type": item["type_label"],
            "author": item["author_name"],
            "correction": item["correction_label"],
            "date": item["date"],
            "file_path": item["file_path"],
            "cover_path": item["cover_path"],
            "remark": item["remark"],
            "parent_code": item["parent_code"],
        }
        extras = {str(extra["field_label"]): extra["value"] for extra in item["extras"]}
        rows.append(
            [values[column.key] for column in models.RESOURCE_COLUMNS]
            + [extras.get(label) for label in extra_labels]
        )
    return rows, extra_labels


def _download_table(
    conn: sqlite3.Connection,
    *,
    type_id: int | None,
    keyword: str | None,
    status_id: int | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[list[list[object]], list[str]]:
    items = download_queries.export_rows(
        conn,
        keyword=keyword,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from,
        date_to=date_to,
    )
    rows: list[list[object]] = []
    for item in items:
        values = {
            "url": item["url"],
            "author": item["author"],
            "type": item["type_label"],
            "date": item["date"],
            "unzip_code": item["unzip_code"],
            "extraction_code": item["extraction_code"],
            "status": item["status_label"],
            "remark": item["remark"],
        }
        rows.append([values[column.key] for column in models.DOWNLOAD_COLUMNS])
    return rows, []


def _author_table(
    conn: sqlite3.Connection,
    *,
    keyword: str | None,
    status_id: int | None,
    type_id: int | None,
) -> tuple[list[list[object]], list[str]]:
    items = author_queries.export_rows(
        conn,
        keyword=keyword,
        favorite_status_id=status_id,
        type_id=type_id,
    )
    rows: list[list[object]] = []
    for item in items:
        values = {
            "name": item["name"],
            "favorite_status": item["favorite_status_label"],
            "deadline": item["deadline"],
            "remark": item["remark"],
            "types": "、".join(str(item_type["label"]) for item_type in item["types"]),
        }
        rows.append([values[column.key] for column in models.AUTHOR_COLUMNS])
    return rows, []
