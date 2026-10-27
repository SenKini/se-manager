"""预检通用小工具：取单元格、判空、日期、引用映射、文件内编号集合。"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import SheetData

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def text(value: Any) -> str | None:
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped or None


def cell(row: tuple[Any, ...], index: int) -> Any:
    return row[index] if index < len(row) else None


def resolve(mapping: dict[str, int], raw: object, label: str, issues: list[str]) -> int | None:
    found_text = text(raw)
    if found_text is None:
        return None
    found = mapping.get(found_text)
    if found is None:
        issues.append(f"{label}不存在：{found_text}")
    return found


def key_of(kind: str, values: dict[str, Any]) -> str | None:
    key = {models.KIND_RESOURCE: "code", models.KIND_DOWNLOAD: "url"}.get(kind, "name")
    return text(values.get(key))


def file_codes(kind: str, sheet: SheetData, mapping: dict[str, int]) -> set[str]:
    if kind != models.KIND_RESOURCE or "code" not in mapping:
        return set()
    index = mapping["code"]
    return {
        str(value).strip() for row in sheet.rows if (value := cell(row, index)) not in (None, "")
    }


def valid_date(value: str) -> bool:
    if not DATE_PATTERN.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
