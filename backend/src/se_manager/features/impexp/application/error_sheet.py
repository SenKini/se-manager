"""给导入失败的工作簿加「错误信息」列与说明页，供用户修正后重新拖回导入。

只在原工作簿首表右侧追加一列，并把全部错误另存到「错误说明」工作表：
- 导入只读第一张表、按表头识别已知列，多于的「错误信息」列与说明页会被忽略；
- 重复导出时复用已有的「错误信息」列并清掉旧标注，不会越加越宽。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from se_manager.features.impexp.domain import models

ERROR_HEADER = "错误信息"
SUMMARY_TITLE = "错误说明"
_ERROR_COLOR = "9C2B2B"
_HEADER_FILL = PatternFill("solid", fgColor="FDE2E2")


def annotate(content: bytes, errors: Sequence[Mapping[str, object]]) -> bytes:
    """读取原 xlsx，逐行写入错误信息并附「错误说明」表，返回新 xlsx 字节。"""
    try:
        workbook = load_workbook(BytesIO(content))
    except Exception as exc:  # openpyxl 的异常类型不稳定，统一转成业务错误
        raise models.ImportFileError("文件不是有效的 xlsx，请另存为 .xlsx 后再试") from exc
    if not workbook.worksheets:
        raise models.ImportFileError("工作簿里没有工作表")
    sheet = workbook.worksheets[0]
    column = _error_column(sheet)
    _clear_error_column(sheet, column)
    header = sheet.cell(row=1, column=column, value=ERROR_HEADER)
    header.font = Font(bold=True, color=_ERROR_COLOR)
    header.fill = _HEADER_FILL
    sheet.column_dimensions[get_column_letter(column)].width = 52

    by_row: dict[int, list[str]] = {}
    notes: list[str] = []
    for item in errors:
        message = str(item.get("message") or "").strip()
        if not message:
            continue
        row = item.get("row")
        if isinstance(row, int) and row >= 2:
            by_row.setdefault(row, []).append(message)
        else:
            notes.append(message)
    for row, messages in by_row.items():
        cell = sheet.cell(row=row, column=column, value="；".join(messages))
        cell.font = Font(color=_ERROR_COLOR)
        cell.alignment = Alignment(wrap_text=True, vertical="top")

    _write_summary(workbook, sheet, by_row, notes)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _error_column(sheet: Worksheet) -> int:
    for column in range(1, sheet.max_column + 1):
        value = sheet.cell(row=1, column=column).value
        if models.normalize_header(value) == ERROR_HEADER:
            return column
    return max(1, sheet.max_column) + 1


def _clear_error_column(sheet: Worksheet, column: int) -> None:
    for row in range(2, sheet.max_row + 1):
        cell = sheet.cell(row=row, column=column)
        if cell.value is None:
            continue
        cell.value = None
        cell.font = Font()
        cell.alignment = Alignment()


def _write_summary(
    workbook: Workbook,
    data_sheet: Worksheet,
    by_row: Mapping[int, list[str]],
    notes: list[str],
) -> None:
    if SUMMARY_TITLE in workbook.sheetnames and workbook[SUMMARY_TITLE] is not data_sheet:
        del workbook[SUMMARY_TITLE]
    summary = workbook.create_sheet(SUMMARY_TITLE)
    summary.append(["行号", "错误信息"])
    for row in sorted(by_row):
        for message in by_row[row]:
            summary.append([str(row), message])
    for message in notes:
        summary.append(["—", message])
    for cell in summary[1]:
        cell.font = Font(bold=True)
        cell.fill = _HEADER_FILL
    summary.column_dimensions["A"].width = 10
    summary.column_dimensions["B"].width = 60
    for row in summary.iter_rows(min_row=2, max_row=summary.max_row):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
