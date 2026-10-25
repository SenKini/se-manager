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


def ref(label: object, key: object = None) -> str:
    """对象引用统一写成「标签（key）」；没有 key 时只写标签。

    日志里凡出现扩展字段、字典项、资源类型，都要带上 key，方便和代码/导入模板对应。
    """
    shown = display(label)
    raw_key = None if key is None else str(key).strip()
    return f"{shown}（{raw_key}）" if raw_key else shown


def note(label: str, value: object) -> str:
    """一行普通信息：「标签：值」。"""
    return f"{label}：{display(value)}"


def change(label: str, old: object, new: object) -> str:
    """一行字段变更：「标题：旧 → 新」。"""
    return f"{label}：{display(old)}{ARROW}{display(new)}"


def block(title: str, rows: Iterable[str] = ()) -> str:
    """首行一句话摘要，其余每行一个字段，日志详情按行渲染。"""
    lines = [title, *(row for row in rows if row)]
    return "\n".join(lines)
