"""预检通用小工具：取单元格、判空、日期归一、引用映射、文件内编号集合。"""

from __future__ import annotations

import os
import re
from datetime import date
from typing import Any

from se_manager.features.impexp.application.lookups import RefIndex
from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import SheetData

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATE_SPLIT = re.compile(r"[-/.]")
_COMPACT_DATE = re.compile(r"^\d{8}$")
_CHINESE_DATE = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日$")
_REF_SEPARATOR = re.compile(r"[,，、;；|]")


def text(value: Any) -> str | None:
    if value is None:
        return None
    stripped = str(value).strip()
    return stripped or None


def cell(row: tuple[Any, ...], index: int) -> Any:
    return row[index] if index < len(row) else None


def resolve(index: RefIndex, raw: object, label: str, issues: list[str]) -> int | None:
    """引用列：名称、别名或 id 都接受；都没有时报可读原因。"""
    found_text = text(raw)
    if found_text is None:
        return None
    found = index.resolve(found_text)
    if found is None:
        issues.append(f"{label}不存在：{found_text}")
    return found


def resolve_many(index: RefIndex, raw: object, label: str, issues: list[str]) -> list[int]:
    """多值引用列：用中英文标点分隔，去重并保持表格里的顺序。"""
    found_text = text(raw)
    if found_text is None:
        return []
    result: list[int] = []
    for part in (piece.strip() for piece in _REF_SEPARATOR.split(found_text)):
        if not part:
            continue
        found = index.resolve(part)
        if found is None:
            issues.append(f"{label}不存在：{part}")
        elif found not in result:
            result.append(found)
    return result


def date_text(raw: object, label: str, issues: list[str]) -> str | None:
    """日期归一成 YYYY-MM-DD；Excel 日期单元格、斜杠、点、年月日与紧凑写法都接受。"""
    value = text(raw)
    if value is None:
        return None
    # Excel 的日期时间单元格会带 T/空格，日期列只取日期部分。
    head = value.split("T", 1)[0].split(" ", 1)[0]
    if head != value and DATE_PATTERN.match(head):
        value = head
    normalized = _date_shape(value)
    if normalized is None or not DATE_PATTERN.match(normalized):
        issues.append(f"{label}格式不是 YYYY-MM-DD：{value}")
        return None
    try:
        date.fromisoformat(normalized)
    except ValueError:
        issues.append(f"{label}不是有效日期：{value}")
        return None
    return normalized


def _date_shape(value: str) -> str | None:
    chinese = _CHINESE_DATE.match(value)
    if chinese is not None:
        year, month, day = (int(part) for part in chinese.groups())
        return f"{year:04d}-{month:02d}-{day:02d}"
    if _COMPACT_DATE.match(value):
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    parts = _DATE_SPLIT.split(value)
    if len(parts) == 3 and len(parts[0]) == 4 and all(part.isdigit() for part in parts):
        return f"{int(parts[0]):04d}-{int(parts[1]):02d}-{int(parts[2]):02d}"
    return value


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


def path_key(raw: object) -> str:
    """比较路径时的归一：Windows 大小写与分隔符差异不算不同路径。"""
    value = text(raw)
    if value is None:
        return ""
    return os.path.normcase(os.path.normpath(value))
