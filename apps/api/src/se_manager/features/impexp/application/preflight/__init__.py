"""导入预检：读 xlsx、逐行校验，全程只读不写库（R-052 / R-054）。"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from se_manager.features.download.domain import models as download_models
from se_manager.features.field.domain.models import FieldValidationError, parse_value
from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.application.parsed import (
    Parsed,
    ParsedRow,
    can_merge,
    duplicate_message,
    merge_row,
)
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context, build
from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import read_sheet

_AUTHOR_TYPE_IDS = frozenset({201, 202, 203, 204, 205})


def parse(conn: sqlite3.Connection, kind: str, mode: str, content: bytes) -> Parsed:
    sheet = read_sheet(content)
    columns = models.COLUMNS_BY_KIND[kind]
    mapping = models.header_map(sheet.headers, columns)
    extras_index = {
        label: index
        for index, header in enumerate(sheet.headers)
        if (label := models.extra_label(header)) is not None
    }
    context = build(conn, kind, sheet, mapping)
    validator = _VALIDATORS[kind]
    rows: list[ParsedRow] = []
    errors: list[dict[str, Any]] = []
    seen: set[str] = set()
    positions: dict[str, int] = {}
    for offset, raw in enumerate(sheet.rows, start=2):
        values = {key: common.cell(raw, index) for key, index in mapping.items()}
        extras = {label: common.cell(raw, index) for label, index in extras_index.items()}
        data, extra_payload, issues = validator(context, values, extras)
        key = common.key_of(kind, values)
        duplicated = key is not None and key in seen
        mergeable = duplicated and can_merge(kind, mode)
        if duplicated and not mergeable and key is not None:
            issues.append(duplicate_message(kind, key))
        if key is not None:
            seen.add(key)
        if issues:
            errors.append({"row": offset, "message": "；".join(issues)})
        elif key is not None and mergeable and key in positions:
            merge_row(rows[positions[key]], ParsedRow(offset, data, extra_payload))
        else:
            if key is not None:
                positions[key] = len(rows)
            rows.append(ParsedRow(offset, data, extra_payload))
    return Parsed(kind, mode, len(sheet.rows), rows, errors)


def _resource(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    lookups = context.lookups
    issues: list[str] = []
    code = common.text(values.get("code"))
    title = common.text(values.get("title"))
    if title is None:
        issues.append("标题不能为空")
    existing = lookups.resources.get(code) if code else None
    type_label = common.text(values.get("type"))
    type_id = lookups.resource_types.get(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    if type_id is None and existing is not None:
        type_id = int(existing["type_id"]) if existing.get("type_id") else None
    if type_id is None and existing is None:
        issues.append("新资源必须填写类型")
    author_id = common.resolve(lookups.authors, values.get("author"), "作者", issues)
    correction_id = common.resolve(
        lookups.corrections, values.get("correction"), "修正情况", issues
    )
    date = common.text(values.get("date"))
    if date and not common.valid_date(date):
        issues.append(f"日期不是 YYYY-MM-DD：{date}")
    parent_code = common.text(values.get("parent_code"))
    known_parent = parent_code in context.file_codes or parent_code in lookups.resources
    if parent_code and not known_parent:
        issues.append(f"父资源编号不存在：{parent_code}")
    extra_payload = _extras(context, type_id, extras, issues)
    data = {
        "code": code,
        "title": title,
        "alias": common.text(values.get("alias")),
        "type_id": type_id,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": date,
        "file_path": common.text(values.get("file_path")),
        "cover_path": common.text(values.get("cover_path")),
        "remark": common.text(values.get("remark")),
        "parent_code": parent_code,
    }
    return data, extra_payload, issues


def _download(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    del extras  # 下载记录没有扩展字段
    lookups = context.lookups
    issues: list[str] = []
    url = common.text(values.get("url"))
    if url is None:
        issues.append("链接不能为空")
    status_label = common.text(values.get("status"))
    status_id = lookups.download_statuses.get(status_label) if status_label else None
    if status_label and status_id is None:
        issues.append(f"下载状态不存在：{status_label}")
    status_id = status_id or download_models.STATUS_PENDING
    path = common.text(values.get("path"))
    if status_id == download_models.STATUS_DOWNLOADED:
        try:
            path = download_models.validate_downloaded_path(path)
        except download_models.DownloadValidationError as exc:
            issues.append(str(exc))
    type_label = common.text(values.get("type"))
    type_id = lookups.resource_types.get(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    date = common.text(values.get("date"))
    if date and not common.valid_date(date):
        issues.append(f"日期不是 YYYY-MM-DD：{date}")
    data = {
        "url": url,
        "author": common.text(values.get("author")),
        "type_id": type_id,
        "date": date,
        "unzip_code": common.text(values.get("unzip_code")),
        "extraction_code": common.text(values.get("extraction_code")),
        "download_status_id": status_id,
        "remark": common.text(values.get("remark")),
        "path": path,
    }
    return data, [], issues


def _author(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    del extras  # 作者没有扩展字段
    lookups = context.lookups
    issues: list[str] = []
    name = common.text(values.get("name"))
    if name is None:
        issues.append("名称不能为空")
    favorite_label = common.text(values.get("favorite_status"))
    favorite_id = _favorite_id(lookups, favorite_label, issues)
    deadline = common.text(values.get("deadline"))
    if deadline and not common.valid_date(deadline):
        issues.append(f"截至日期不是 YYYY-MM-DD：{deadline}")
    raw_types = common.text(values.get("types")) or ""
    type_ids: list[int] = []
    for label in (part.strip() for part in re.split(r"[、,，;；]", raw_types)):
        if not label:
            continue
        type_id = lookups.author_types.get(label)
        if type_id is None or type_id not in _AUTHOR_TYPE_IDS:
            issues.append(f"作者类型不存在：{label}")
        elif type_id not in type_ids:
            type_ids.append(type_id)
    data = {
        "name": name,
        "favorite_status_id": favorite_id,
        "deadline": deadline,
        "remark": common.text(values.get("remark")),
        "type_ids": type_ids,
    }
    return data, [], issues


def _extras(
    context: Context,
    type_id: int | None,
    extras: dict[str, Any],
    issues: list[str],
) -> list[dict[str, Any]]:
    if not extras or type_id is None:
        return []
    definitions = context.lookups.field_definitions(context.conn, type_id)
    payload: list[dict[str, Any]] = []
    for label, raw in extras.items():
        label_text = common.text(raw)
        if label_text is None:
            continue
        definition = definitions.get(label)
        if definition is None:
            issues.append(f"扩展字段不存在或未挂在该类型上：{label}")
            continue
        try:
            value = parse_value(label_text, str(definition["type"]))
        except FieldValidationError as exc:
            issues.append(f"扩展字段「{label}」：{exc}")
            continue
        payload.append({"field_id": int(definition["id"]), "value": value})
    return payload


def _favorite_id(
    lookups: lookup_module.Lookups, label: str | None, issues: list[str]
) -> int | None:
    if label is None:
        return None
    if label.isdigit():
        value = int(label)
        if value in lookups.favorite_statuses.values():
            return value
    found = lookups.favorite_statuses.get(label)
    if found is None:
        issues.append(f"收藏状态不存在：{label}")
    return found


_VALIDATORS = {
    models.KIND_RESOURCE: _resource,
    models.KIND_DOWNLOAD: _download,
    models.KIND_AUTHOR: _author,
}
