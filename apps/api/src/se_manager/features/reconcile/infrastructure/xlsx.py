"""对账差异导出 xlsx：表头与结果页一致（R-037, C-34）。"""

from __future__ import annotations

from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font

from se_manager.features.reconcile.domain import models

HEADERS: tuple[str, ...] = ("编号", "标题", "期望路径", "差异")
COLUMN_WIDTHS: tuple[int, ...] = (22, 34, 60, 44)


def export_kind(kind: str, items: list[dict[str, Any]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = models.KIND_LABELS.get(kind, kind)[:31]
    sheet.append(list(HEADERS))
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for index, width in enumerate(COLUMN_WIDTHS, start=1):
        sheet.column_dimensions[_column_letter(index)].width = width
    for item in items:
        sheet.append([item.get("code"), item.get("title"), item.get("path"), item.get("reason")])
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def filename(kind: str, stamp: str) -> str:
    return f"reconcile_{kind}_{stamp}.xlsx"


def _column_letter(index: int) -> str:
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters
