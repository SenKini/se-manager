"""xlsx 读取：把第一个工作表读成「表头 + 字符串行」，供导入预检使用。"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from io import BytesIO

from openpyxl import load_workbook

from se_manager.features.impexp.domain.models import ImportFileError

MAX_DATA_ROWS = 20000


@dataclass(slots=True)
class SheetData:
    headers: tuple[str, ...]
    rows: list[tuple[str | None, ...]]


def read_sheet(content: bytes) -> SheetData:
    if not content:
        raise ImportFileError("上传的文件是空的")
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl 的异常类型不稳定，统一转成 400
        raise ImportFileError("文件不是有效的 xlsx，请另存为 .xlsx 后再试") from exc
    try:
        sheet = workbook.worksheets[0] if workbook.worksheets else None
        if sheet is None:
            raise ImportFileError("工作簿里没有工作表")
        iterator = sheet.iter_rows(values_only=True)
        header_row = next(iterator, None)
        if header_row is None:
            raise ImportFileError("工作表为空，缺少表头")
        headers = tuple(cell_text(value) or "" for value in header_row)
        rows: list[tuple[str | None, ...]] = []
        for raw in iterator:
            values = tuple(cell_text(value) for value in raw)
            if not any(values):
                continue
            rows.append(values)
            if len(rows) > MAX_DATA_ROWS:
                raise ImportFileError(f"一次最多导入 {MAX_DATA_ROWS} 行，请拆分文件")
        return SheetData(headers=headers, rows=rows)
    finally:
        workbook.close()


def cell_text(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d") if value.time() == dt.time(0, 0) else value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).strip()
    return text or None
