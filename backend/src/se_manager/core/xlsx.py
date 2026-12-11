"""通用 xlsx 写出（openpyxl）：表头、文本格式、下拉校验、说明页与列宽。

导入导出共用同一套写出规则：
- 数据单元格按文本写（`number_format="@"`），避免 Excel 把编号、路径、日期重新解释；
- 引用列可以挂下拉，选项放在隐藏的「选项」表里，用定义名称给数据验证引用；
- 说明页与数据表同文件，模板自带用法与可选值。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

_HEADER_FILL = PatternFill("solid", fgColor="F3EAD3")
_MAX_WIDTH = 60
_MIN_WIDTH = 10
_BLANK_ROWS = 60
_OPTIONS_TITLE = "选项"
_NOTES_TITLE = "说明"

SheetSpec = tuple[str, Sequence[str], Sequence[Sequence[object]]]


def simple_sheet(
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> bytes:
    """单工作表 xlsx：第一行表头，其余为数据（按文本写，避免公式注入）。"""
    return sheets_bytes(((title, headers, rows),), force_text=True)


def sheets_bytes(
    sheets: Sequence[SheetSpec], *, force_text: bool = False
) -> bytes:
    """多工作表 xlsx，按传入顺序写；默认不转换类型（测试造数据用）。"""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for title, headers, rows in sheets:
        _write_sheet(
            workbook.create_sheet(_safe_title(title)),
            headers,
            rows,
            force_text=force_text,
        )
    return _save(workbook)


def table_bytes(
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
    *,
    dropdowns: Mapping[int, Sequence[str]] | None = None,
    notes: Sequence[Sequence[object]] | None = None,
    note_headers: Sequence[str] = (),
) -> bytes:
    """导入导出用的数据表：全部单元格按文本写，引用列带下拉，说明另起一页。

    `dropdowns` 的键是数据列的 0 基下标。下拉只做提示，不阻止手填——导入同时接受
    名称与 id，Excel 的强制校验会把这个能力挡掉。
    """
    workbook = Workbook()
    workbook.remove(workbook.active)
    sheet = workbook.create_sheet(_safe_title(title))
    _write_text_sheet(sheet, headers, rows)
    options = _write_options(workbook, headers, dropdowns or {})
    _attach_dropdowns(sheet, options)
    if notes:
        _write_sheet(workbook.create_sheet(_NOTES_TITLE), note_headers, notes, force_text=True)
    return _save(workbook)


def _write_sheet(
    sheet: Worksheet,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
    *,
    force_text: bool = False,
) -> None:
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    if force_text:
        for row in sheet.iter_rows(min_row=2, max_row=sheet.max_row):
            for cell in row:
                _force_text(cell)
    _style_header(sheet)
    sheet.freeze_panes = "A2"
    _apply_widths(sheet, headers, rows)


def _write_text_sheet(
    sheet: Worksheet,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> None:
    sheet.append(list(headers))
    for row in rows:
        sheet.append([_as_text(value) for value in row])
    for row in sheet.iter_rows(min_row=2, max_row=sheet.max_row):
        for cell in row:
            _force_text(cell)
    # 整列也设成文本：用户继续往下填或从别处粘贴时，Excel 不会把内容改成数字/日期。
    for column_index in range(1, len(headers) + 1):
        sheet.column_dimensions[get_column_letter(column_index)].number_format = "@"
    _style_header(sheet)
    sheet.freeze_panes = "A2"
    if headers:
        sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(1, len(rows) + 1)}"
    _apply_widths(sheet, headers, rows)


def _style_header(sheet: Worksheet) -> None:
    for cell in sheet[1]:
        _force_text(cell)
        cell.font = Font(bold=True)
        cell.fill = _HEADER_FILL


def _write_options(
    workbook: Workbook,
    headers: Sequence[str],
    dropdowns: Mapping[int, Sequence[str]],
) -> list[tuple[str, str]]:
    """把下拉选项写进隐藏页并登记定义名称，返回 (定义名称, 目标单元格前缀)。"""
    cleaned = {
        column: _clean_options(values)
        for column, values in sorted(dropdowns.items())
        if 0 <= column < len(headers)
    }
    cleaned = {column: values for column, values in cleaned.items() if values}
    if not cleaned:
        return []
    sheet = workbook.create_sheet(_OPTIONS_TITLE)
    attached: list[tuple[str, str]] = []
    for offset, (column, values) in enumerate(cleaned.items(), start=1):
        letter = get_column_letter(offset)
        header = sheet.cell(row=1, column=offset, value=headers[column])
        header.font = Font(bold=True)
        for row_index, value in enumerate(values, start=2):
            _force_text(sheet.cell(row=row_index, column=offset, value=value))
        sheet.column_dimensions[letter].width = min(
            max(_display_width(max(values, key=_display_width)) + 2, _MIN_WIDTH), _MAX_WIDTH
        )
        name = f"opt_{offset}"
        workbook.defined_names.add(
            DefinedName(name, attr_text=f"'{_OPTIONS_TITLE}'!${letter}$2:${letter}${len(values) + 1}")
        )
        attached.append((name, get_column_letter(column + 1)))
    sheet.sheet_state = "hidden"
    return attached


def _attach_dropdowns(sheet: Worksheet, attached: Sequence[tuple[str, str]]) -> None:
    if not attached:
        return
    last_row = max(sheet.max_row + _BLANK_ROWS, 200)
    for name, letter in attached:
        validation = DataValidation(
            type="list",
            formula1=name,
            allow_blank=True,
            showErrorMessage=False,
        )
        sheet.add_data_validation(validation)
        validation.add(f"{letter}2:{letter}{last_row}")


def _clean_options(values: Sequence[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = "" if value is None else str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return tuple(result)


def _apply_widths(
    sheet: Worksheet,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> None:
    for index, header in enumerate(headers, start=1):
        width = _display_width(str(header))
        for row in rows[:200]:
            value = row[index - 1] if index - 1 < len(row) else None
            width = max(width, _display_width("" if value is None else str(value)))
        sheet.column_dimensions[get_column_letter(index)].width = min(
            max(width + 2, _MIN_WIDTH), _MAX_WIDTH
        )


def _display_width(text: str) -> int:
    """估算显示宽度：CJK 与全角字符按 2 列算，避免中文列名被压得太窄。"""
    return sum(2 if ord(char) > 0x2E80 else 1 for char in text)


def _as_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return str(value)


def _force_text(cell: Any) -> None:
    """按文本保存：`=` 开头的值不能被 Excel 当成公式执行。"""
    cell.number_format = "@"
    if cell.data_type == "f":
        cell.data_type = "s"


def _safe_title(title: str) -> str:
    cleaned = "".join("_" if char in r"[]:*?/\\" else char for char in title).strip()
    return (cleaned or "数据")[:31]


def _save(workbook: Workbook) -> bytes:
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
