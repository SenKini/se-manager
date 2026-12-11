"""Excel 自动类型转换提醒：只提示、不阻断导入。

Excel 会把 `00123` 存成数字、把 `1-2` 存成日期、把 `50%` 存成 0.5。值已经无法还原，
但读取时保留了单元格的原始类型，可以在预检里指出哪一列可能被改写过。
"""

from __future__ import annotations

from typing import Any

from se_manager.features.impexp.domain import models
from se_manager.features.impexp.infrastructure.xlsx import (
    KIND_BOOL,
    KIND_DATE,
    KIND_NUMBER,
    SheetData,
)

MAX_WARNINGS = 100


def collect(
    sheet: SheetData,
    columns: tuple[models.Column, ...],
    mapping: dict[str, int],
) -> tuple[list[dict[str, Any]], int]:
    """返回（最多 MAX_WARNINGS 条提醒，实际提醒总数）。"""
    by_key = {column.key: column for column in columns}
    warnings: list[dict[str, Any]] = []
    total = 0
    for row_index, kinds in enumerate(sheet.kinds):
        row = sheet.rows[row_index]
        row_number = sheet.numbers[row_index] if row_index < len(sheet.numbers) else row_index + 2
        for key, column_index in mapping.items():
            column = by_key.get(key)
            if column is None or column.kind != models.KIND_TEXT:
                continue
            kind = kinds[column_index] if column_index < len(kinds) else "empty"
            value = row[column_index] if column_index < len(row) else None
            if value is None:
                continue
            message = _message(column, kind, value)
            if message is None:
                continue
            total += 1
            if len(warnings) < MAX_WARNINGS:
                warnings.append({"row": row_number, "message": message})
    return warnings, total


def _message(column: models.Column, kind: str, value: object) -> str | None:
    header = column.header
    if kind == KIND_DATE:
        return (
            f"「{header}」列填的是 {value}，Excel 已按日期存储；"
            "如果原文本不是日期，请把该列设为文本格式后重新输入"
        )
    if kind == KIND_BOOL:
        return f"「{header}」列填的是 {value}，Excel 已按布尔值存储；请改用文本内容"
    if kind == KIND_NUMBER and column.guard:
        return (
            f"「{header}」列是数字格式（{value}），前导零或超过 15 位的数字可能已丢失；"
            "建议把该列设为文本格式"
        )
    return None
