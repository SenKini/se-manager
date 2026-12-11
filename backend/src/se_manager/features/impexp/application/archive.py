"""归档清单的 xlsx 导入导出：一行一条，二级条目用「上级来源路径」挂到一级。

导出只读、导入只解析，两者都不碰数据库与磁盘；归档执行仍走 `/archive/execute`。
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from se_manager.features.archive.domain import models as archive_models
from se_manager.features.field.application import queries as field_queries
from se_manager.features.impexp.application import conversions, layout
from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context
from se_manager.features.impexp.application.preflight.resource import extras_payload
from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import read_sheet
from se_manager.features.resource.application import queries as resource_queries
from se_manager.features.resource.application.type_choices import child_type_id


def export_file(
    conn: sqlite3.Connection, items: Sequence[Mapping[str, Any]]
) -> tuple[bytes, str]:
    lookups = lookup_module.build(conn)
    definitions = field_queries.all_definitions(conn)
    extra_labels = _extra_labels(definitions, items)
    rows: list[list[object]] = []
    for item in items:
        rows.append(_parent_row(item, lookups, extra_labels, definitions))
        for child in item.get("children") or []:
            if isinstance(child, Mapping):
                rows.append(_child_row(item, child, lookups, extra_labels, definitions))
    content = layout.sheet_bytes(
        models.KIND_ARCHIVE,
        rows,
        lookups_obj=lookups,
        extra_labels=extra_labels,
    )
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return content, f"archive_list_{stamp}.xlsx"


def parse(conn: sqlite3.Connection, content: bytes) -> dict[str, Any]:
    sheet = read_sheet(content)
    if not sheet.rows:
        raise models.ImportValidationError("工作表里没有数据行")
    columns = models.ARCHIVE_COLUMNS
    mapping = models.header_map(sheet.headers, columns)
    extras_index = {
        label: index
        for index, header in enumerate(sheet.headers)
        if (label := models.extra_label(header)) is not None
    }
    lookups = lookup_module.build(conn)
    context = Context(conn=conn, lookups=lookups, file_codes=set())
    warnings, warning_total = conversions.collect(sheet, columns, mapping)

    parents: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    pending: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for position, raw in enumerate(sheet.rows):
        offset = sheet.numbers[position] if position < len(sheet.numbers) else position + 2
        values = {key: common.cell(raw, index) for key, index in mapping.items()}
        extras = {label: common.cell(raw, index) for label, index in extras_index.items()}
        parent_path = _path_text(values.get("parent_path"))
        if parent_path is None:
            _read_parent(context, offset, values, extras, parents, order, errors)
        else:
            pending.append(
                {
                    "row": offset,
                    "parent_path": parent_path,
                    "values": values,
                    "extras": extras,
                }
            )

    children = 0
    for entry in pending:
        parent = parents.get(common.path_key(entry["parent_path"]))
        if parent is None:
            errors.append(
                {
                    "row": entry["row"],
                    "message": f"上级来源路径不存在：{entry['parent_path']}",
                }
            )
            continue
        outcome = _read_child(
            context,
            entry["values"],
            entry["extras"],
            parent["item"].get("type_id"),
        )
        child, issues = outcome
        if child is None or issues:
            errors.append({"row": entry["row"], "message": "；".join(issues)})
            continue
        if any(
            existing["name"].casefold() == child["name"].casefold()
            for existing in parent["item"]["children"]
        ):
            errors.append(
                {"row": entry["row"], "message": f"二级条目名称重复：{child['name']}"}
            )
            continue
        parent["item"]["children"].append(child)
        children += 1

    items = [parents[key]["item"] for key in order]
    if len(items) > archive_models.MAX_ITEMS:
        raise models.ImportValidationError(
            f"一次最多导入 {archive_models.MAX_ITEMS} 条一级条目，请拆分文件"
        )
    errors.sort(key=lambda item: int(item["row"]))
    return {
        "kind": models.KIND_ARCHIVE,
        "total": len(sheet.rows),
        "valid": len(items),
        "children": children,
        "errors": errors,
        "warnings": warnings,
        "warning_total": warning_total,
        "items": items,
    }


def _read_parent(
    context: Context,
    row: int,
    values: Mapping[str, Any],
    extras: Mapping[str, Any],
    parents: dict[str, dict[str, Any]],
    order: list[str],
    errors: list[dict[str, Any]],
) -> None:
    issues: list[str] = []
    path = _path_text(values.get("source_path"))
    if path is None:
        errors.append(
            {
                "row": row,
                "message": "一级条目缺少来源路径；二级条目请填写上级来源路径",
            }
        )
        return
    if not Path(path).is_absolute():
        errors.append({"row": row, "message": f"来源路径必须是绝对路径：{path}"})
        return
    key = common.path_key(path)
    if key in parents:
        errors.append({"row": row, "message": f"来源路径重复：{path}"})
        return
    type_id = common.resolve(
        context.lookups.resource_types, values.get("type"), "资源类型", issues
    )
    if type_id is not None and not resource_queries.is_root_resource_type(context.conn, type_id):
        label = context.lookups.resource_types.label(type_id) or str(type_id)
        issues.append(f"一级条目的类型必须是一级资源类型：{label}")
    author_id = common.resolve(context.lookups.authors, values.get("author"), "作者", issues)
    correction_id = common.resolve(
        context.lookups.corrections, values.get("correction"), "修正情况", issues
    )
    date_value = common.date_text(values.get("date"), "日期", issues)
    if type_id is None and _has_extras(extras):
        issues.append("填写了扩展字段但没有选择资源类型")
    item = {
        "path": path,
        "title": common.text(values.get("title")) or _default_title(path),
        "alias": common.text(values.get("alias")),
        "type_id": type_id,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": date_value,
        "remark": common.text(values.get("remark")),
        "cover_path": _path_text(values.get("cover_path")),
        "extras": extras_payload(context, type_id, dict(extras), issues),
        "children": [],
    }
    if issues:
        errors.append({"row": row, "message": "；".join(issues)})
        return
    parents[key] = {"row": row, "item": item}
    order.append(key)


def _read_child(
    context: Context,
    values: Mapping[str, Any],
    extras: Mapping[str, Any],
    parent_type_id: int | None,
) -> tuple[dict[str, Any] | None, list[str]]:
    issues: list[str] = []
    raw_name = common.text(values.get("name"))
    if raw_name is None:
        issues.append("二级条目缺少条目名称")
        return None, issues
    try:
        name = archive_models.normalize_child_name(raw_name)
    except archive_models.ArchiveValidationError as error:
        issues.append(str(error))
        return None, issues
    type_id = common.resolve(
        context.lookups.resource_types, values.get("type"), "资源类型", issues
    )
    author_id = common.resolve(context.lookups.authors, values.get("author"), "作者", issues)
    correction_id = common.resolve(
        context.lookups.corrections, values.get("correction"), "修正情况", issues
    )
    date_value = common.date_text(values.get("date"), "日期", issues)
    effective_type = type_id or child_type_id(context.conn, parent_type_id, None)
    if effective_type is None and _has_extras(extras):
        issues.append("填写了扩展字段但没有可用类型")
    child = {
        "name": name,
        "title": common.text(values.get("title")) or _child_title(name),
        "alias": common.text(values.get("alias")),
        "type_id": type_id,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": date_value,
        "remark": common.text(values.get("remark")),
        "cover_path": _path_text(values.get("cover_path")),
        "extras": extras_payload(context, effective_type, dict(extras), issues),
    }
    return child, issues


def _default_title(path: str) -> str:
    source = Path(path)
    if source.exists():
        return archive_models.default_title(source)
    return archive_models.title_from_name(source.name, is_dir=not source.suffix)


def _child_title(name: str) -> str:
    return archive_models.title_from_name(name, is_dir=not Path(name).suffix)


def _path_text(value: object) -> str | None:
    text = common.text(value)
    if text is None:
        return None
    return text.strip().strip('"') or None


def _extra_labels(
    definitions: Mapping[int, Mapping[str, Any]], items: Sequence[Mapping[str, Any]]
) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for item in items:
        for entry in _extras(item):
            label = _field_label(definitions, entry)
            if label is not None and label not in seen:
                seen.add(label)
                labels.append(label)
        for child in item.get("children") or []:
            if not isinstance(child, Mapping):
                continue
            for entry in _extras(child):
                label = _field_label(definitions, entry)
                if label is not None and label not in seen:
                    seen.add(label)
                    labels.append(label)
    return labels


def _field_label(
    definitions: Mapping[int, Mapping[str, Any]], entry: Mapping[str, Any]
) -> str | None:
    field_id = _optional_int(entry.get("field_id"))
    if field_id is None:
        return None
    definition = definitions.get(field_id)
    return None if definition is None else str(definition["label"])


def _extras(item: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    raw = item.get("extras")
    if not isinstance(raw, list):
        return []
    return [entry for entry in raw if isinstance(entry, Mapping)]


def _has_extras(extras: Mapping[str, Any]) -> bool:
    return any(common.text(value) is not None for value in extras.values())


def _parent_row(
    item: Mapping[str, Any],
    lookups: lookup_module.Lookups,
    extra_labels: Sequence[str],
    definitions: Mapping[int, Mapping[str, Any]],
) -> list[object]:
    return [
        _text(item.get("path")),
        "",
        "",
        _text(item.get("title")),
        _text(item.get("alias")),
        lookups.resource_types.label(item.get("type_id")) or "",
        lookups.authors.label(item.get("author_id")) or "",
        lookups.corrections.label(item.get("correction_id")) or "",
        _text(item.get("date")),
        _text(item.get("remark")),
        _text(item.get("cover_path")),
        *_extra_values(item, extra_labels, definitions),
    ]


def _child_row(
    parent: Mapping[str, Any],
    child: Mapping[str, Any],
    lookups: lookup_module.Lookups,
    extra_labels: Sequence[str],
    definitions: Mapping[int, Mapping[str, Any]],
) -> list[object]:
    return [
        "",
        _text(parent.get("path")),
        _text(child.get("name")),
        _text(child.get("title")),
        _text(child.get("alias")),
        lookups.resource_types.label(child.get("type_id")) or "",
        lookups.authors.label(child.get("author_id")) or "",
        lookups.corrections.label(child.get("correction_id")) or "",
        _text(child.get("date")),
        _text(child.get("remark")),
        _text(child.get("cover_path")),
        *_extra_values(child, extra_labels, definitions),
    ]


def _extra_values(
    item: Mapping[str, Any],
    extra_labels: Sequence[str],
    definitions: Mapping[int, Mapping[str, Any]],
) -> list[str]:
    values: dict[str, str] = {}
    for entry in _extras(item):
        field_id = _optional_int(entry.get("field_id"))
        definition = definitions.get(field_id) if field_id is not None else None
        if definition is None:
            continue
        value = entry.get("value")
        values[str(definition["label"])] = "" if value is None else str(value)
    return [values.get(label, "") for label in extra_labels]


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError:
        return None
