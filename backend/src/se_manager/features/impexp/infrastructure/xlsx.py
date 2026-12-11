"""xlsx 读取：把第一个工作表读成「表头 + 字符串行 + 原始单元格类型」。

原始类型只用于提醒 Excel 的自动转换（数字丢前导零、日期改文本），不参与取值：
所有字段最终仍按字符串交给预检，引用列再解析成 id。
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import load_workbook

from se_manager.features.impexp.domain.models import ImportFileError

MAX_DATA_ROWS = 20000

KIND_EMPTY = "empty"
KIND_TEXT = "text"
KIND_NUMBER = "number"
KIND_DATE = "date"
KIND_BOOL = "bool"


@dataclass(slots=True)
class SheetData:
    headers: tuple[str, ...]
    rows: list[tuple[str | None, ...]]
    kinds: list[tuple[str, ...]]
    # 每行在 Excel 里的真实行号：跳过空行后，报错行号仍与用户看到的一致。
    numbers: list[int]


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
        kinds: list[tuple[str, ...]] = []
        numbers: list[int] = []
        for number, raw in enumerate(iterator, start=2):
            values = tuple(cell_text(value) for value in raw)
            if not any(values):
                continue
            rows.append(values)
            kinds.append(tuple(cell_kind(value) for value in raw))
            numbers.append(number)
            if len(rows) > MAX_DATA_ROWS:
                raise ImportFileError(f"一次最多导入 {MAX_DATA_ROWS} 行，请拆分文件")
        return SheetData(headers=headers, rows=rows, kinds=kinds, numbers=numbers)
    finally:
        workbook.close()


def cell_text(value: object) -> str | None:
    """单元格转文本：日期变 ISO，整数不出现 `.0`，大浮点不写成科学计数法。"""
    if value is None:
        return None
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d") if value.time() == dt.time(0, 0) else value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dt.time):
        return value.isoformat()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _float_text(value)
    text = str(value).replace("\ufeff", "").strip()
    return text or None


def cell_kind(value: object) -> str:
    if value is None:
        return KIND_EMPTY
    if isinstance(value, bool):
        return KIND_BOOL
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return KIND_DATE
    if isinstance(value, (int, float)):
        return KIND_NUMBER
    return KIND_TEXT if str(value).strip() else KIND_EMPTY


def _float_text(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    text = format(value, ".15g")
    if "e" in text.lower():
        try:
            text = format(Decimal(text), "f")
        except InvalidOperation:
            return repr(value)
    return text
