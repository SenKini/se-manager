"""资源写用例：校验、编号、文件类型自动维护、删除时同步删文件（R-015 / R-017 / R-022）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from se_manager.core.logfmt import block, change, display
from se_manager.core.values import optional_text
from se_manager.features.field.application import queries as field_queries
from se_manager.features.field.domain.models import FieldValidationError, parse_value
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application import queries
from se_manager.features.resource.application.codes import allocate_code
from se_manager.features.resource.application.errors import ValidationError
from se_manager.features.resource.domain.models import FILE_TYPE_DIRECTORY, FILE_TYPE_FILE
from se_manager.features.resource.infrastructure import repository

_TEXT_FIELDS = ("alias", "cover_path", "date", "remark")
_INT_FIELDS = ("type_id", "author_id", "correction_id")

# 变更日志用的字段中文名（R-047：记改前值 → 改后值）。
_DIFF_LABELS: tuple[tuple[str, str], ...] = (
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


def create_resource(
    conn: sqlite3.Connection,
    *,
    code: str | None = None,
    title: str | None = None,
    type_id: int | None = None,
    alias: str | None = None,
    cover_path: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    date: str | None = None,
    file_path: str | None = None,
    remark: str | None = None,
    extras: list[Mapping[str, Any]] | None = None,
    parent_id: int | None = None,
) -> dict[str, Any]:
    _ensure_type(conn, type_id)
    normalized_path = _normalize_path(file_path)
    parent = _resolve_parent(conn, parent_id, normalized_path)
    data: dict[str, Any] = {
        "code": code or allocate_code(conn, type_id),
        "title": _require_title(title),
        "parent_id": parent_id,
        "level": 0 if parent is None else int(parent["level"]) + 1,
        "type_id": type_id,
        "alias": optional_text(alias, strip=True),
        "cover_path": optional_text(cover_path, strip=True),
        "author_id": author_id,
        "correction_id": correction_id,
        "date": optional_text(date, strip=True),
        "file_path": normalized_path,
        "file_type_id": _detect_file_type(normalized_path),
        "remark": optional_text(remark, strip=True),
    }
    resource_id = repository.insert_resource(conn, data)
    if extras is not None:
        _replace_extras(conn, resource_id, type_id, extras)
    detail = queries.get_detail(conn, resource_id)
    write_log(
        conn,
        content=block(f"资源新增：{detail['code']}", [f"标题：{detail['title']}"]),
    )
    return detail


def update_resource(
    conn: sqlite3.Connection, resource_id: int, **changes: object
) -> dict[str, Any]:
    before = queries.get_detail(conn, resource_id)
    extras = cast("list[Mapping[str, Any]] | None", changes.pop("extras", None))
    data = _collect_changes(conn, changes)
    repository.update_resource(conn, resource_id, data)
    if extras is not None:
        _replace_extras(conn, resource_id, data.get("type_id", before["type_id"]), extras)
    after = queries.get_detail(conn, resource_id)
    parts = _describe_changes(before, after, data)
    if extras is not None:
        parts.extend(_describe_extra_changes(before["extras"], after["extras"]))
    if parts:
        write_log(conn, content=block(f"编辑资源 {after['code']}", parts))
    return after


def batch_update_resources(
    conn: sqlite3.Connection, resource_ids: list[int], **changes: object
) -> dict[str, Any]:
    """批量填写资源字段：只改传入的字段，空值表示清空，与单条编辑同语义。"""
    data = _collect_changes(conn, changes)
    if not data:
        raise ValidationError("请选择要填写的字段")
    wanted = list(dict.fromkeys(resource_ids))
    if not wanted:
        raise ValidationError("请选择要填写的资源")
    updated: list[int] = []
    skipped: list[dict[str, Any]] = []
    for resource_id in wanted:
        if repository.get_resource(conn, resource_id) is None:
            skipped.append({"id": resource_id, "reason": "资源不存在"})
            continue
        repository.update_resource(conn, resource_id, data)
        updated.append(resource_id)
    if updated:
        labels = dict(_DIFF_LABELS)
        sample = queries.get_detail(conn, updated[0])
        display_names = {
            "type_id": "type_label",
            "author_id": "author_name",
            "correction_id": "correction_label",
        }
        parts = [f"条目：{len(updated)} 条"]
        for name in data:
            shown = sample.get(display_names.get(name, name))
            parts.append(f"{labels.get(name, name)}：{display(shown)}")
        if skipped:
            parts.append(f"跳过：{len(skipped)} 条")
        write_log(conn, content=block("批量填写资源", parts))
    return {"updated": updated, "skipped": skipped}


def _describe_changes(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    changed: Mapping[str, Any],
) -> list[str]:
    parts: list[str] = []
    for name, label in _DIFF_LABELS:
        if name not in changed:
            continue
        if display(before.get(name)) != display(after.get(name)):
            parts.append(change(label, before.get(name), after.get(name)))
    return parts


def _collect_changes(conn: sqlite3.Connection, changes: Mapping[str, object]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if "title" in changes:
        data["title"] = _require_title(changes["title"])
    for name in _TEXT_FIELDS:
        if name in changes:
            data[name] = optional_text(changes[name], strip=True)
    for name in _INT_FIELDS:
        if name in changes:
            data[name] = _optional_int(changes[name])
    if "type_id" in changes:
        _ensure_type(conn, data["type_id"])
    if "file_path" in changes:
        normalized_path = _normalize_path(optional_text(changes["file_path"], strip=True))
        data["file_path"] = normalized_path
        data["file_type_id"] = _detect_file_type(normalized_path)
    return data


def _replace_extras(
    conn: sqlite3.Connection,
    resource_id: int,
    type_id: int | None,
    extras: list[Mapping[str, Any]],
) -> None:
    definitions = field_queries.applicable_definitions(conn, type_id) if type_id else {}
    values: dict[int, str | None] = {}
    for item in extras:
        field_id = _optional_int(item.get("field_id"))
        if field_id is None:
            raise ValidationError("扩展字段缺少 field_id")
        definition = definitions.get(field_id)
        if definition is None:
            raise ValidationError(f"该资源类型没有此扩展字段: {field_id}")
        try:
            values[field_id] = parse_value(item.get("value"), str(definition["type"]))
        except FieldValidationError as exc:
            raise ValidationError(str(exc)) from exc
    repository.replace_extras(conn, resource_id, values)


def _describe_extra_changes(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> list[str]:
    old = {int(item["field_id"]): item for item in before}
    new = {int(item["field_id"]): item for item in after}
    parts: list[str] = []
    for field_id in sorted(old.keys() | new.keys()):
        previous = old.get(field_id)
        current = new.get(field_id)
        label = (current or previous or {})["field_label"]
        old_value = previous["value"] if previous else None
        new_value = current["value"] if current else None
        if display(old_value) != display(new_value):
            parts.append(change(f"扩展字段 {label}", old_value, new_value))
    return parts


def _resolve_parent(
    conn: sqlite3.Connection, parent_id: int | None, file_path: str | None
) -> Mapping[str, Any] | None:
    """二级资源：父级必须存在、最多两级、文件必须落在父目录内（R-004）。"""
    if parent_id is None:
        return None
    parent = repository.get_resource(conn, parent_id)
    if parent is None:
        raise ValidationError(f"父资源不存在: {parent_id}")
    if int(parent["level"]) >= 1:
        raise ValidationError("最多两级，二级资源下不能再挂子级")
    parent_path = parent["file_path"]
    if file_path and parent_path:
        try:
            Path(file_path).resolve().relative_to(Path(str(parent_path)).resolve())
        except ValueError as exc:
            raise ValidationError(f"二级资源必须位于一级资源目录内: {file_path}") from exc
    return cast("Mapping[str, Any]", parent)


def _ensure_type(conn: sqlite3.Connection, type_id: int | None) -> None:
    if type_id is None:
        return
    if not repository.type_belongs_to_resources(conn, type_id):
        raise ValidationError(f"资源类型不存在: {type_id}")


def _require_title(value: object) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValidationError("标题不能为空")
    return text


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError as exc:
        raise ValidationError(f"需要整数值: {value}") from exc


def _normalize_path(value: str | None) -> str | None:
    text = optional_text(value, strip=True)
    if text is None:
        return None
    return str(Path(text).expanduser().resolve())


def _detect_file_type(file_path: str | None) -> int | None:
    if file_path is None:
        return None
    return FILE_TYPE_DIRECTORY if Path(file_path).is_dir() else FILE_TYPE_FILE
