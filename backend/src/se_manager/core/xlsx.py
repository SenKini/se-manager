"""通用 xlsx 写出（openpyxl）：表头加粗、冻结首行、按内容估算列宽。"""

from __future__ import annotations

from collections.abc import Sequence
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

_HEADER_FILL = PatternFill("solid", fgColor="F3EAD3")
_MAX_WIDTH = 60

SheetSpec = tuple[str, Sequence[str], Sequence[Sequence[object]]]


def simple_sheet(
    title: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> bytes:
    """单工作表 xlsx：第一行表头，其余为数据。"""
    return sheets_bytes(((title, headers, rows),))


def sheets_bytes(sheets: Sequence[SheetSpec]) -> bytes:
    """多工作表 xlsx，按传入顺序写。"""
    workbook = Workbook()
    default = workbook.active
    workbook.remove(default)
    for title, headers, rows in sheets:
        _write_sheet(workbook.create_sheet(_safe_title(title)), headers, rows)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _write_sheet(
    sheet: Worksheet, headers: Sequence[str], rows: Sequence[Sequence[object]]
) -> None:
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = _HEADER_FILL
    sheet.freeze_panes = "A2"
    for index, header in enumerate(headers, start=1):
        width = len(str(header)) * 2
        for row in rows[:50]:
            value = row[index - 1] if index - 1 < len(row) else None
            width = max(width, len("" if value is None else str(value)))
        sheet.column_dimensions[get_column_letter(index)].width = min(
            max(width + 2, 10), _MAX_WIDTH
        )


def _safe_title(title: str) -> str:
    cleaned = "".join("_" if char in r"[]:*?/\\" else char for char in title).strip()
    return (cleaned or "数据")[:31]
