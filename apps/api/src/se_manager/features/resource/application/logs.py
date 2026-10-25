"""资源日志文案：新增/编辑/批量/删除统一格式，类型与扩展字段一律带 key。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from se_manager.core.logfmt import block, change, display, note, ref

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
    rows = [note("类型", ref(detail.get("type_label"), detail.get("type_key")))]
    if parent is not None:
        rows.append(note("上级资源", f"{parent['code']} {parent['title']}"))
    for label, name in (
        ("作者", "author_name"),
        ("修正情况", "correction_label"),
        ("日期", "date"),
        ("文件", "file_path"),
        ("别名", "alias"),
        ("封面", "cover_path"),
        ("备注", "remark"),
    ):
        if display(detail.get(name)) != "无":
            rows.append(note(label, detail.get(name)))
    rows.extend(extra_rows(detail.get("extras")))
    rows.append(note("来源", source))
    return block(f"新增资源：{detail['code']} {detail['title']}", rows)


def updated(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    changed: Iterable[str],
    *,
    extras_changed: bool,
) -> str:
    """编辑资源：只列实际变化的字段，标题带上标题便于人读。"""
    rows: list[str] = []
    wanted = set(changed)
    for name, label in FIELD_LABELS:
        if name not in wanted:
            continue
        old_value = _shown(before, name)
        new_value = _shown(after, name)
        if display(old_value) != display(new_value):
            rows.append(change(label, old_value, new_value))
    if extras_changed:
        rows.extend(extra_changes(before.get("extras"), after.get("extras")))
    if not rows:
        return ""
    return block(f"编辑资源：{after['code']} {after['title']}", rows)


def batch(
    sample: Mapping[str, Any],
    changed: Iterable[str],
    *,
    total: int,
    codes: Sequence[str],
    skipped: int,
) -> str:
    """批量填写资源：列条目数、涉及的编号与写入的字段值。"""
    rows = [note("编号", _join(codes))]
    for name, label in FIELD_LABELS:
        if name in changed:
            rows.append(note(label, _shown(sample, name)))
    if skipped:
        rows.append(note("跳过", f"{skipped} 条"))
    return block(f"批量填写资源：{total} 条", rows)


def extra_rows(extras: Iterable[Mapping[str, Any]] | None) -> list[str]:
    rows: list[str] = []
    for item in extras or ():
        if display(item.get("value")) == "无":
            continue
        label = ref(item.get("field_label"), item.get("field_key"))
        rows.append(note(f"扩展字段 {label}", item.get("value")))
    return rows


def extra_changes(
    before: Iterable[Mapping[str, Any]] | None,
    after: Iterable[Mapping[str, Any]] | None,
) -> list[str]:
    old = {int(item["field_id"]): item for item in before or ()}
    new = {int(item["field_id"]): item for item in after or ()}
    rows: list[str] = []
    for field_id in sorted(old.keys() | new.keys()):
        previous = old.get(field_id)
        current = new.get(field_id)
        source = current or previous or {}
        old_value = None if previous is None else previous.get("value")
        new_value = None if current is None else current.get("value")
        if display(old_value) == display(new_value):
            continue
        label = ref(source.get("field_label"), source.get("field_key"))
        rows.append(change(f"扩展字段 {label}", old_value, new_value))
    return rows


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
