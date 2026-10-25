"""字段值归一化：把请求里的可选文本 / 整数统一成 None 或目标类型。"""

from __future__ import annotations


def optional_text(value: object, *, strip: bool = False) -> str | None:
    """空值返回 None；strip=True 时先去掉首尾空白（用于用户输入的名称类字段）。"""
    if value is None:
        return None
    text = str(value)
    if strip:
        text = text.strip()
    return text or None


def optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    return int(str(value))
