"""字段用例：新增/编辑/批量删除，类型变更前的存量值校验（R-043 / R-044 / R-045）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.core.logfmt import changed, display, entry, field, ref
from se_manager.features.field.application.errors import (
    FieldKeyConflictError,
    FieldNotFoundError,
    FieldTypeConflictError,
    FieldValidationFailed,
)
from se_manager.features.field.domain import models
from se_manager.features.field.infrastructure import repository
from se_manager.features.log.application.writer import write_log

_DIFF_LABELS = (("label", "标签"), ("key", "key"), ("type", "类型"), ("sort_order", "排序"))

ROOT_RESOURCE_TYPE_ID = 2

# 字段值类型的中文名：日志里写成「文本（text）」，与接口下发的值对应。
TYPE_LABELS = {"text": "文本", "date": "日期", "number": "数字"}


def create_field(
    conn: sqlite3.Connection,
    *,
    type_id: int,
    key: str,
    label: str | None = None,
    type: str = models.DEFAULT_FIELD_TYPE,
    sort_order: int | None = None,
) -> dict[str, Any]:
    _ensure_attachable(conn, type_id)
    normalized_key = models.normalize_key(key)
    normalized = {
        "type_id": type_id,
        "key": normalized_key,
        "label": models.normalize_label(label or normalized_key),
        "type": models.normalize_type(type),
        "sort_order": models.normalize_sort_order(sort_order),
    }
    if repository.find_key(conn, type_id, normalized_key) is not None:
        raise FieldKeyConflictError(f"该资源类型下 key 已存在: {normalized_key}")
    field_id = repository.insert_field(conn, normalized)
    write_log(
        conn,
        content=entry(
            f"新增扩展字段：{ref(normalized['label'], normalized['key'])}",
            after=[
                field("所属类型", _type_ref(conn, type_id)),
                field("字段类型", _type_name(normalized["type"])),
                field("key", normalized["key"]),
                field("标签", normalized["label"]),
            ],
        ),
    )
    return _detail(conn, field_id)


def update_field(
    conn: sqlite3.Connection,
    field_id: int,
    *,
    key: object = None,
    label: object = None,
    type: object = None,
    sort_order: object = None,
) -> dict[str, Any]:
    before = _require(conn, field_id)
    data = _collect_updates(
        conn, field_id, before, key=key, label=label, type=type, sort_order=sort_order
    )
    if not data:
        return dict(before)
    if data.get("key") is not None and repository.find_key(
        conn, int(before["type_id"]), str(data["key"]), exclude_id=field_id
    ):
        raise FieldKeyConflictError(f"该资源类型下 key 已存在: {data['key']}")
    repository.update_field(conn, field_id, data)
    after = _detail(conn, field_id)
    old_rows, new_rows = _change_parts(before, after, data)
    if new_rows:
        header = ref(after["label"], after["key"])
        write_log(
            conn,
            content=entry(f"编辑扩展字段：{header}", before=old_rows, after=new_rows),
        )
    return after


def delete_fields(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise FieldValidationFailed("请选择要删除的字段")
    labels: list[str] = []
    values = 0
    for field_id in wanted:
        row = repository.get_field(conn, field_id)
        if row is None:
            raise FieldNotFoundError(f"扩展字段不存在: {field_id}")
        labels.append(ref(row["label"] or row["key"], row["key"]))
        values += repository.extra_value_count(conn, field_id)
    repository.delete_fields(conn, wanted)
    write_log(
        conn,
        content=entry(
            f"删除扩展字段：{'、'.join(labels)}",
            before=[field("扩展值", f"{values} 条一并删除")],
        ),
    )
    return {"deleted": wanted}


def _collect_updates(
    conn: sqlite3.Connection,
    field_id: int,
    before: sqlite3.Row,
    *,
    key: object,
    label: object,
    type: object,
    sort_order: object,
) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if key is not None:
        data["key"] = models.normalize_key(key)
    if label is not None:
        data["label"] = models.normalize_label(label)
    if sort_order is not None:
        data["sort_order"] = models.normalize_sort_order(sort_order)
    if type is not None:
        new_type = models.normalize_type(type)
        if new_type != before["type"]:
            _ensure_values_parse(conn, field_id, new_type)
        data["type"] = new_type
    return data


def _change_parts(
    before: sqlite3.Row, after: dict[str, Any], data: dict[str, Any]
) -> tuple[list[str], list[str]]:
    old_rows: list[str] = []
    new_rows: list[str] = []
    for name, label_text in _DIFF_LABELS:
        if name not in data or display(before[name]) == display(after[name]):
            continue
        if name == "type":
            old_value: object = _type_name(before[name])
            new_value: object = _type_name(after[name])
        else:
            old_value = before[name]
            new_value = after[name]
        old_row, new_row = changed(label_text, old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    return old_rows, new_rows


def _type_ref(conn: sqlite3.Connection, type_id: int) -> str:
    row = repository.get_type(conn, type_id)
    return ref(None if row is None else row["label"], None if row is None else row["key"])


def _type_name(value: object) -> str:
    text = str(value)
    return ref(TYPE_LABELS.get(text, text), text)


def _ensure_attachable(conn: sqlite3.Connection, type_id: int) -> None:
    if not repository.type_exists(conn, type_id):
        raise FieldValidationFailed(f"资源类型不存在: {type_id}")
    if repository.is_root_type(conn, type_id):
        raise FieldValidationFailed("扩展字段只能挂在一级或二级资源类型上")
    if not repository.descendants(conn, ROOT_RESOURCE_TYPE_ID):
        raise FieldValidationFailed("资源类型大类缺失")
    ancestors = repository.ancestor_chain(conn, type_id)
    if ROOT_RESOURCE_TYPE_ID not in ancestors:
        raise FieldValidationFailed("扩展字段只能挂在资源类型的下级类型上")
    if len(ancestors) > 3:
        raise FieldValidationFailed("扩展字段只能挂在一级或二级资源类型上")


def _ensure_values_parse(conn: sqlite3.Connection, field_id: int, new_type: str) -> None:
    conflicts: list[dict[str, Any]] = []
    for row in repository.value_rows(conn, field_id):
        try:
            models.parse_value(row["value"], new_type)
        except models.FieldValidationError:
            conflicts.append(
                {
                    "resource_id": int(row["resource_id"]),
                    "resource_code": row["code"],
                    "title": row["title"],
                    "value": row["value"],
                }
            )
    if conflicts:
        raise FieldTypeConflictError(
            f"有 {len(conflicts)} 条存量值无法按新类型解析，未修改字段类型",
            details={"conflicts": conflicts},
        )


def _require(conn: sqlite3.Connection, field_id: int) -> sqlite3.Row:
    row = repository.get_field(conn, field_id)
    if row is None:
        raise FieldNotFoundError(f"扩展字段不存在: {field_id}")
    return row


def _detail(conn: sqlite3.Connection, field_id: int) -> dict[str, Any]:
    row = _require(conn, field_id)
    return {**dict(row), "value_count": repository.extra_value_count(conn, field_id)}
