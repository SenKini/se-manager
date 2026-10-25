"""日志文案的排版与取值展示：空值写「无」、布尔写「是 / 否」，多行便于人读。"""

from __future__ import annotations

from collections.abc import Iterable

ARROW = " → "


def display(value: object) -> str:
    if value is None or value == "":
        return "无"
    if isinstance(value, bool):
        return "是" if value else "否"
    return str(value)


def change(label: str, old: object, new: object) -> str:
    """一行字段变更：「标题：旧 → 新」。"""
    return f"{label}：{display(old)}{ARROW}{display(new)}"


def block(title: str, rows: Iterable[str] = ()) -> str:
    """首行一句话摘要，其余每行一个字段，日志详情按行渲染。"""
    lines = [title, *(row for row in rows if row)]
    return "\n".join(lines)
