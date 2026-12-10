"""日志文案：首行「动作：对象」，随后按需给「执行前：」「执行后：」两段明细。"""

from __future__ import annotations

from collections.abc import Iterable

BEFORE_TITLE = "执行前："
AFTER_TITLE = "执行后："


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


def field(label: str, value: object) -> str:
    """一行明细：「字段: 值」。"""
    return f"{label}: {display(value)}"


def changed(label: str, before: object, after: object) -> tuple[str, str]:
    """返回「执行前」「执行后」各一行，供 entry() 分段拼装。"""
    return field(label, before), field(label, after)


def entry(title: str, *, before: Iterable[str] = (), after: Iterable[str] = ()) -> str:
    """一条日志：首行「{动作}：{对象}」，再按段列执行前 / 执行后的字段值。"""
    lines = [title]
    old_rows = [row for row in before if row]
    new_rows = [row for row in after if row]
    if old_rows:
        lines.append(BEFORE_TITLE)
        lines.extend(old_rows)
    if new_rows:
        lines.append(AFTER_TITLE)
        lines.extend(new_rows)
    return "\n".join(lines)
