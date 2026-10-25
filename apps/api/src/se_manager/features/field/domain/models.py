"""扩展字段领域模型：值类型、解析与字段校验（R-043 / R-044）。"""

from __future__ import annotations

import re
from datetime import date

FIELD_TYPES: tuple[str, ...] = ("text", "date", "number")
DEFAULT_FIELD_TYPE = "text"

_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_]{1,50}$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LABEL_LIMIT = 50
_SORT_LIMIT = 10_000


class FieldValidationError(ValueError):
    """字段定义或字段值不合法（映射成 400）。"""


def normalize_type(raw: object) -> str:
    text = _optional_text(raw) or DEFAULT_FIELD_TYPE
    if text not in FIELD_TYPES:
        raise FieldValidationError(f"字段类型只能是 {'/'.join(FIELD_TYPES)}")
    return text


def normalize_key(raw: object) -> str:
    text = _optional_text(raw)
    if text is None:
        raise FieldValidationError("key 不能为空")
    if not _KEY_PATTERN.match(text):
        raise FieldValidationError("key 只能是字母、数字、下划线，长度 1-50")
    return text


def normalize_label(raw: object) -> str:
    text = _optional_text(raw)
    if text is None:
        raise FieldValidationError("label 不能为空")
    if len(text) > _LABEL_LIMIT:
        raise FieldValidationError(f"label 不能超过 {_LABEL_LIMIT} 个字符")
    return text


def normalize_sort_order(raw: object) -> int:
    if raw is None or raw == "":
        return 0
    try:
        order = int(str(raw))
    except ValueError as exc:
        raise FieldValidationError("sort_order 必须是整数") from exc
    if order < 0 or order > _SORT_LIMIT:
        raise FieldValidationError(f"sort_order 需要在 0-{_SORT_LIMIT} 之间")
    return order


def parse_value(raw: object, field_type: str) -> str | None:
    """按字段类型解析值；空值视为未填（None），解析失败抛 FieldValidationError。"""
    text = _optional_text(raw)
    if text is None:
        return None
    if field_type == "number":
        try:
            number = float(text)
        except ValueError as exc:
            raise FieldValidationError(f"「{text}」不是合法数字") from exc
        return _format_number(number)
    if field_type == "date":
        if not _DATE_PATTERN.match(text):
            raise FieldValidationError(f"「{text}」不是合法日期（YYYY-MM-DD）")
        try:
            date.fromisoformat(text)
        except ValueError as exc:
            raise FieldValidationError(f"「{text}」不是合法日期（YYYY-MM-DD）") from exc
        return text
    if field_type == "text":
        return text
    raise FieldValidationError(f"未知字段类型: {field_type}")


def _format_number(number: float) -> str:
    if number.is_integer():
        return str(int(number))
    return repr(number)


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
