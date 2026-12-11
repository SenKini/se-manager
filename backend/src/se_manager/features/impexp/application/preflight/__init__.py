"""导入预检：读 xlsx、逐行校验，全程只读不写库（R-052 / R-054）。"""

from __future__ import annotations

import sqlite3
from typing import Any

from se_manager.features.impexp.application import conversions
from se_manager.features.impexp.application.parsed import (
    Parsed,
    ParsedRow,
    can_merge,
    duplicate_message,
    merge_row,
)
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.author import author_row
from se_manager.features.impexp.application.preflight.context import build
from se_manager.features.impexp.application.preflight.download import download_row
from se_manager.features.impexp.application.preflight.resource import resource_row
from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import read_sheet


def parse(conn: sqlite3.Connection, kind: str, mode: str, content: bytes) -> Parsed:
    sheet = read_sheet(content)
    if not sheet.rows:
        raise models.ImportValidationError("工作表里没有数据行")
    columns = models.COLUMNS_BY_KIND[kind]
    mapping = models.header_map(sheet.headers, columns)
    extras_index = {
        label: index
        for index, header in enumerate(sheet.headers)
        if (label := models.extra_label(header)) is not None
    }
    context = build(conn, kind, sheet, mapping)
    validator = VALIDATORS[kind]
    warnings, warning_total = conversions.collect(sheet, columns, mapping)
    rows: list[ParsedRow] = []
    errors: list[dict[str, Any]] = []
    seen: set[str] = set()
    positions: dict[str, int] = {}
    for position, raw in enumerate(sheet.rows):
        offset = sheet.numbers[position] if position < len(sheet.numbers) else position + 2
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
    return Parsed(kind, mode, len(sheet.rows), rows, errors, warnings, warning_total)


VALIDATORS = {
    models.KIND_RESOURCE: resource_row,
    models.KIND_DOWNLOAD: download_row,
    models.KIND_AUTHOR: author_row,
}
