"""字典写用例：新增/改标签/删除，内置项与引用校验（R-040 / R-041 / I-02）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.core.logfmt import changed, display, entry, field, ref
from se_manager.features.dictionary.application.errors import (
    DictBuiltinError,
    DictKeyConflictError,
    DictNotFoundError,
    DictValidationError,
)
from se_manager.features.dictionary.domain import models
from se_manager.features.dictionary.infrastructure import repository
from se_manager.features.log.application.writer import write_log


class _Unset:
    """区分「没传该字段」与「传了 null」。"""


UNSET = _Unset()


def create_item(
    conn: sqlite3.Connection,
    *,
    parent_id: int,
    key: str | None = None,
    value: str | None = None,
    label: str,
) -> dict[str, Any]:
    parent = _require_item(conn, parent_id)
    depth = _child_depth(conn, parent)
    normalized_label = models.normalize_label(label)
    normalized_key = models.normalize_key(key)
    normalized_value = models.normalize_value(value)
    if (
        depth == models.DEPTH_ITEM
        and int(parent["id"]) == models.ROOT_RESOURCE_TYPE
        and normalized_key is None
    ):
        raise DictValidationError("资源类型的 key 不能为空（资源编号前缀取 key）")
    if (
        normalized_key is not None
        and repository.find_key(conn, int(parent["id"]), normalized_key) is not None
    ):
        raise DictKeyConflictError(f"同一父级下 key 已存在: {normalized_key}")
    item_id = repository.insert_item(
        conn,
        {
            "parent_id": int(parent["id"]),
            "key": normalized_key,
            "value": normalized_value,
            "label": normalized_label,
        },
    )
    write_log(
        conn,
        content=entry(
            f"新增字典项：{ref(normalized_label, normalized_key)}",
            after=[
                field("父级", ref(parent["label"], parent["key"])),
                field("key", normalized_key),
                field("value", normalized_value),
                field("标签", normalized_label),
            ],
        ),
    )
    return _detail(conn, item_id)


def update_item(
    conn: sqlite3.Connection,
    item_id: int,
    *,
    key: object = UNSET,
    value: object = UNSET,
    label: object = UNSET,
) -> dict[str, Any]:
    row = dict(_require_item(conn, item_id))
    if models.is_builtin(item_id) and (key is not UNSET or value is not UNSET):
        raise DictBuiltinError("内置项不可删除，只能改标签")
    data: dict[str, Any] = {}
    if key is not UNSET:
        data["key"] = models.normalize_key(key)
    if value is not UNSET:
        data["value"] = models.normalize_value(value)
    if label is not UNSET:
        data["label"] = models.normalize_label(label)
    if not data:
        return _detail(conn, item_id)
    parent_id = row["parent_id"]
    if (
        data.get("key") is not None
        and parent_id is not None
        and repository.find_key(conn, int(parent_id), str(data["key"]), exclude_id=item_id)
    ):
        raise DictKeyConflictError(f"同一父级下 key 已存在: {data['key']}")
    repository.update_item(conn, item_id, data)
    after = _detail(conn, item_id)
    old_rows: list[str] = []
    new_rows: list[str] = []
    for label_text, name in (("标签", "label"), ("key", "key"), ("value", "value")):
        if name not in data or display(row.get(name)) == display(after.get(name)):
            continue
        old_row, new_row = changed(label_text, row.get(name), after.get(name))
        old_rows.append(old_row)
        new_rows.append(new_row)
    if new_rows:
        header = ref(after["label"], after["key"])
        write_log(
            conn,
            content=entry(f"编辑字典项：{header}", before=old_rows, after=new_rows),
        )
    return after


def delete_items(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    """逐项校验：大类、内置项、仍被引用的项跳过并给原因，其余照常删除（R-041）。"""
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise DictValidationError("请选择要删除的字典项")
    deleted: list[int] = []
    skipped: list[dict[str, Any]] = []
    labels: list[str] = []
    for item_id in wanted:
        row = repository.get_item(conn, item_id)
        if row is None:
            skipped.append({"id": item_id, "label": "", "reason": "字典项不存在"})
            continue
        reason = _block_reason(conn, row)
        if reason is not None:
            skipped.append({"id": item_id, "label": str(row["label"] or ""), "reason": reason})
            continue
        repository.delete_items(conn, [item_id])
        deleted.append(item_id)
        labels.append(ref(row["label"], row["key"]))
    if deleted:
        rows = [field("跳过", f"{len(skipped)} 项")] if skipped else []
        rows.extend(
            field("跳过原因", f"{ref(item['label'], None)}（{item['reason']}）") for item in skipped
        )
        write_log(conn, content=entry(f"删除字典项：{'、'.join(labels)}", before=rows))
    return {"deleted": deleted, "skipped": skipped}


def _block_reason(conn: sqlite3.Connection, row: sqlite3.Row) -> str | None:
    item_id = int(row["id"])
    if row["parent_id"] is None:
        return "大类不可删除"
    if models.is_builtin(item_id):
        return "内置项不可删除，只能改标签"
    counts = repository.reference_counts(conn, item_id)
    blocked = [f"{name} {count} 处" for name, count in counts.items() if count > 0]
    return f"被{'、'.join(blocked)}引用" if blocked else None


def _require_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row:
    row = repository.get_item(conn, item_id)
    if row is None:
        raise DictNotFoundError(f"字典项不存在: {item_id}")
    return row


def _child_depth(conn: sqlite3.Connection, parent: sqlite3.Row) -> int:
    if parent["parent_id"] is None:
        return models.DEPTH_ITEM
    grand = repository.get_item(conn, int(parent["parent_id"]))
    if grand is not None and grand["parent_id"] is not None:
        raise DictValidationError("字典最多三级，不能继续添加子项")
    return models.DEPTH_SUB


def _detail(conn: sqlite3.Connection, item_id: int) -> dict[str, Any]:
    row = _require_item(conn, item_id)
    return {**dict(row), "builtin": models.is_builtin(item_id)}
