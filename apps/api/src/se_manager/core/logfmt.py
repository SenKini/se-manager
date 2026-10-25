"""日志文案里的值展示：空值写「无」，布尔写「是 / 否」。"""

from __future__ import annotations


def display(value: object) -> str:
    if value is None or value == "":
        return "无"
    if isinstance(value, bool):
        return "是" if value else "否"
    return str(value)
