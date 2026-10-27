"""导出与模板：三类对象转成 xlsx（R-051 / R-052 / R-055）。"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from se_manager.core.xlsx import sheets_bytes, simple_sheet
from se_manager.features.author.application import queries as author_queries
from se_manager.features.download.application import queries as download_queries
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
    headers, rows = export_table(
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
    title = models.KIND_LABELS[kind]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return simple_sheet(title, headers, rows), f"{kind}_{stamp}.xlsx"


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
) -> tuple[list[str], list[list[object]]]:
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
    return _author_table(conn, keyword=keyword, status_id=status_id, type_id=type_id)


def template_file(kind: str) -> tuple[bytes, str]:
    columns = models.COLUMNS_BY_KIND[kind]
    headers = [column.display_header for column in columns]
    example = models.EXAMPLES[kind]
    notes = [
        (
            column.display_header,
            "必填" if column.required else "可选",
            example[index] if index < len(example) else "",
        )
        for index, column in enumerate(columns)
    ]
    notes.extend(
        [
            (
                "扩展:<字段名>",
                "可选",
                "扩展列的表头写成「扩展:字段标签」，只对该资源类型已定义的字段生效",
            ),
            ("列序", "说明", "按表头名识别，列序可变、多余列忽略、缺列按空处理"),
            ("留空", "说明", "更新已有记录时，留空的字段会被清空（整行覆盖）"),
            ("同编号多行", "说明", "仅覆盖模式合并为一次更新，增量模式视为重复编号"),
        ]
    )
    stamp = datetime.now().strftime("%Y%m%d")
    content = sheets_bytes(
        (
            (models.KIND_LABELS[kind], headers, ()),
            ("示例与说明", ("列名", "是否必填", "示例值"), notes),
        )
    )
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
) -> tuple[list[str], list[list[object]]]:
    items = resource_queries.export_rows(
        conn,
        type_id=type_id,
        keyword=keyword,
        author_id=author_id,
        correction_id=correction_id,
        date_from=date_from,
        date_to=date_to,
    )
    extra_labels = _ordered(
        list(dict.fromkeys(str(extra["field_label"]) for item in items for extra in item["extras"]))
    )
    base = [column.display_header for column in models.RESOURCE_COLUMNS]
    extra_headers = [models.extra_header(label) for label in extra_labels]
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
    return base + extra_headers, rows


def _download_table(
    conn: sqlite3.Connection,
    *,
    type_id: int | None,
    keyword: str | None,
    status_id: int | None,
    date_from: str | None,
    date_to: str | None,
) -> tuple[list[str], list[list[object]]]:
    items = download_queries.export_rows(
        conn,
        keyword=keyword,
        status_id=status_id,
        type_id=type_id,
        date_from=date_from,
        date_to=date_to,
    )
    rows = [
        [
            item["url"],
            item["author"],
            item["type_label"],
            item["date"],
            item["unzip_code"],
            item["extraction_code"],
            item["status_label"],
            item["remark"],
            item["path"],
        ]
        for item in items
    ]
    return [column.display_header for column in models.DOWNLOAD_COLUMNS], rows


def _author_table(
    conn: sqlite3.Connection,
    *,
    keyword: str | None,
    status_id: int | None,
    type_id: int | None,
) -> tuple[list[str], list[list[object]]]:
    items = author_queries.export_rows(
        conn,
        keyword=keyword,
        favorite_status_id=status_id,
        type_id=type_id,
    )
    rows = [
        [
            item["name"],
            item["favorite_status_label"],
            item["deadline"],
            item["remark"],
            "、".join(str(item_type["label"]) for item_type in item["types"]),
        ]
        for item in items
    ]
    return [column.display_header for column in models.AUTHOR_COLUMNS], rows


def _ordered(labels: list[str]) -> list[str]:
    return labels
