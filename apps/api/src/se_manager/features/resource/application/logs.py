"""资源日志文案：首行「动作：对象」，其余按「执行前 / 执行后」列字段值。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from se_manager.core.logfmt import changed, display, entry, field, ref

# 资源字段的中文名（R-047：记改前值 → 改后值）。
FIELD_LABELS: tuple[tuple[str, str], ...] = (
    ("title", "标题"),
    ("alias", "别名"),
    ("type_id", "类型"),
    ("author_id", "作者"),
    ("correction_id", "修正情况"),
    ("date", "日期"),
    ("file_path", "文件路径"),
    ("cover_path", "封面路径"),
    ("remark", "备注"),
)


def created(detail: Mapping[str, Any], *, source: str, parent: Mapping[str, Any] | None) -> str:
    """新增资源：标题带编号与标题，明细列全部字段、扩展字段与来源。"""
    rows = [field("类型", ref(detail.get("type_label"), detail.get("type_key")))]
    if parent is not None:
        rows.append(field("上级资源", f"{parent['code']} {parent['title']}"))
    for label, name in (
        ("作者", "author_name"),
        ("修正情况", "correction_label"),
        ("日期", "date"),
        ("文件路径", "file_path"),
        ("别名", "alias"),
        ("封面路径", "cover_path"),
        ("备注", "remark"),
    ):
        if display(detail.get(name)) != "无":
            rows.append(field(label, detail.get(name)))
    rows.extend(extra_rows(detail.get("extras")))
    rows.append(field("来源", source))
    return entry(f"新增资源：{detail['code']} {detail['title']}", after=rows)


def updated(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    changed_names: Iterable[str],
    *,
    extras_changed: bool,
) -> str:
    """编辑资源：只列实际变化的字段，标题带上标题便于人读。"""
    old_rows: list[str] = []
    new_rows: list[str] = []
    wanted = set(changed_names)
    for name, label in FIELD_LABELS:
        if name not in wanted:
            continue
        old_value = _shown(before, name)
        new_value = _shown(after, name)
        if display(old_value) == display(new_value):
            continue
        old_row, new_row = changed(label, old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    if extras_changed:
        extra_old, extra_new = extra_changes(before.get("extras"), after.get("extras"))
        old_rows.extend(extra_old)
        new_rows.extend(extra_new)
    if not new_rows:
        return ""
    return entry(
        f"编辑资源：{after['code']} {after['title']}",
        before=old_rows,
        after=new_rows,
    )


def batch(
    sample: Mapping[str, Any],
    changed_names: Iterable[str],
    *,
    total: int,
    codes: Sequence[str],
    skipped: int,
) -> str:
    """批量填写资源：列条目数、涉及的编号与写入的字段值。"""
    rows = [field("编号", _join(codes))]
    for name, label in FIELD_LABELS:
        if name in changed_names:
            rows.append(field(label, _shown(sample, name)))
    if skipped:
        rows.append(field("跳过", f"{skipped} 条"))
    return entry(f"批量填写资源：{total} 条", after=rows)


def covers_assigned(mode_label: str, codes: Sequence[str], *, skipped: int) -> str:
    """批量分配封面：记录方式、涉及的编号与跳过条数。"""
    rows = [field("方式", mode_label), field("编号", _join(codes))]
    if skipped:
        rows.append(field("跳过", f"{skipped} 条"))
    return entry(f"批量分配封面：{len(codes)} 条", after=rows)


def extra_rows(extras: Iterable[Mapping[str, Any]] | None) -> list[str]:
    rows: list[str] = []
    for item in extras or ():
        if display(item.get("value")) == "无":
            continue
        label = ref(item.get("field_label"), item.get("field_key"))
        rows.append(field(f"扩展字段 {label}", item.get("value")))
    return rows


def extra_changes(
    before: Iterable[Mapping[str, Any]] | None,
    after: Iterable[Mapping[str, Any]] | None,
) -> tuple[list[str], list[str]]:
    old = {int(item["field_id"]): item for item in before or ()}
    new = {int(item["field_id"]): item for item in after or ()}
    old_rows: list[str] = []
    new_rows: list[str] = []
    for field_id in sorted(old.keys() | new.keys()):
        previous = old.get(field_id)
        current = new.get(field_id)
        source = current or previous or {}
        old_value = None if previous is None else previous.get("value")
        new_value = None if current is None else current.get("value")
        if display(old_value) == display(new_value):
            continue
        label = ref(source.get("field_label"), source.get("field_key"))
        old_row, new_row = changed(f"扩展字段 {label}", old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    return old_rows, new_rows


def _shown(detail: Mapping[str, Any], name: str) -> object:
    if name == "type_id":
        return ref(detail.get("type_label"), detail.get("type_key"))
    if name == "author_id":
        return detail.get("author_name")
    if name == "correction_id":
        return detail.get("correction_label")
    return detail.get(name)


def _join(codes: Sequence[str]) -> str:
    shown = list(codes)[:10]
    text = "、".join(shown)
    return text + ("…" if len(codes) > len(shown) else "")
