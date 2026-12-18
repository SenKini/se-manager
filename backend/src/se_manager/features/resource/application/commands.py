"""资源写用例：校验、编号、文件类型自动维护、删除时同步删文件（R-015 / R-017 / R-022）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from se_manager.core.values import optional_text
from se_manager.features.field.application import queries as field_queries
from se_manager.features.field.domain.models import FieldValidationError, parse_value
from se_manager.core.logstore import write_log
from se_manager.features.resource.application import covers, logs as resource_logs
from se_manager.features.resource.application import placement, queries, validation
from se_manager.features.resource.application.codes import allocate_code, note_code
from se_manager.features.resource.application.errors import ValidationError, translate_conflicts
from se_manager.features.resource.domain.models import FILE_TYPE_DIRECTORY, FILE_TYPE_FILE
from se_manager.features.resource.infrastructure import repository

_TEXT_FIELDS = ("alias", "cover_path", "date", "remark")
_INT_FIELDS = ("type_id", "author_id", "correction_id")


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
    log_source: str = "手动新增",
    move_file: bool = False,
) -> dict[str, Any]:
    _validate_new(conn, type_id, author_id, correction_id, parent_id)
    # 自动封面必须在搬移/改名前按源路径查找，否则同目录同名图或目录首图就找不到了。
    source_path = _normalize_path(file_path) if move_file else None
    auto_cover = None
    if (
        move_file
        and source_path is not None
        and optional_text(cover_path, strip=True) is None
    ):
        auto_cover = covers.find_auto_cover(Path(source_path))
    normalized_path, resolved_code, parent = _prepare_storage(
        conn,
        type_id=type_id,
        parent_id=parent_id,
        file_path=file_path,
        code=code,
        move_file=move_file,
    )
    resolved_cover = optional_text(cover_path, strip=True)
    if auto_cover is not None and source_path is not None and normalized_path is not None:
        resolved_cover = covers.relocate_auto_cover(
            auto_cover, source=Path(source_path), moved=Path(normalized_path)
        )
    data: dict[str, Any] = {
        "code": resolved_code,
        "title": _require_title(title),
        "parent_id": parent_id,
        "level": 0 if parent is None else int(parent["level"]) + 1,
        "type_id": type_id,
        "alias": optional_text(alias, strip=True),
        "cover_path": resolved_cover,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": optional_text(date, strip=True),
        "file_path": normalized_path,
        "file_type_id": _detect_file_type(normalized_path),
        "remark": optional_text(remark, strip=True),
    }
    resource_id = _persist_new(conn, data, extras, type_id, normalized_path, file_path, move_file)
    detail = queries.get_detail(conn, resource_id)
    write_log(
        conn,
        content=resource_logs.created(detail, source=log_source, parent=parent),
    )
    return detail


def _validate_new(
    conn: sqlite3.Connection,
    type_id: int | None,
    author_id: int | None,
    correction_id: int | None,
    parent_id: int | None,
) -> None:
    """新增前的类型与引用校验：根级不能用二级类型，作者/修正情况必须存在。"""
    validation.ensure_type(conn, type_id)
    validation.ensure_references(conn, author_id, correction_id)
    if parent_id is None:
        validation.ensure_root_type(conn, type_id)


def _prepare_storage(
    conn: sqlite3.Connection,
    *,
    type_id: int | None,
    parent_id: int | None,
    file_path: str | None,
    code: str | None,
    move_file: bool,
) -> tuple[str | None, str, Mapping[str, Any] | None]:
    """解析目标路径与父级并完成编号分配；搬文件模式下先把文件搬进父目录。"""
    normalized_path = _normalize_path(file_path)
    # 搬文件模式下来源还在别处，等搬进父目录后再校验归属
    parent = _resolve_parent(conn, parent_id, None if move_file else normalized_path, type_id)
    # 显式编号要先把流水号抬到该值，否则之后的自动分配会撞号（R-001）
    resolved_code = code or allocate_code(conn, type_id)
    if code:
        note_code(conn, code)
    if move_file:
        normalized_path = placement.place_new_file(conn, normalized_path, resolved_code, parent)
    if parent is not None:
        validation.ensure_inside_parent(parent["file_path"], normalized_path)
    return normalized_path, resolved_code, parent


def _persist_new(
    conn: sqlite3.Connection,
    data: dict[str, Any],
    extras: list[Mapping[str, Any]] | None,
    type_id: int | None,
    normalized_path: str | None,
    source_path: str | None,
    move_file: bool,
) -> int:
    """写库并写扩展值；失败时把已搬走的文件搬回来源位置。"""
    try:
        with translate_conflicts(str(data["code"])):
            resource_id = repository.insert_resource(conn, data)
            if extras is not None:
                _replace_extras(conn, resource_id, type_id, extras)
    except BaseException:
        if move_file and normalized_path and source_path:
            placement.restore(Path(normalized_path), Path(str(source_path)))
        raise
    return resource_id


def update_resource(
    conn: sqlite3.Connection, resource_id: int, **changes: object
) -> dict[str, Any]:
    before = queries.get_detail(conn, resource_id)
    extras = cast("list[Mapping[str, Any]] | None", changes.pop("extras", None))
    data = _collect_changes(conn, changes)
    if "type_id" in data:
        validation.ensure_type_for_resource(conn, resource_id, data["type_id"])
    repository.update_resource(conn, resource_id, data)
    if extras is not None:
        _replace_extras(conn, resource_id, data.get("type_id", before["type_id"]), extras)
    after = queries.get_detail(conn, resource_id)
    content = resource_logs.updated(before, after, data, extras_changed=extras is not None)
    if content:
        write_log(conn, content=content)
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
        row = repository.get_resource(conn, resource_id)
        if row is None:
            skipped.append({"id": resource_id, "reason": "资源不存在"})
            continue
        if "type_id" in data:
            try:
                validation.ensure_type_for_resource(conn, resource_id, data["type_id"])
            except ValidationError as exc:
                skipped.append({"id": resource_id, "reason": str(exc)})
                continue
        repository.update_resource(conn, resource_id, data)
        updated.append(resource_id)
    if updated:
        sample = queries.get_detail(conn, updated[0])
        codes = [
            str(row["code"])
            for resource_id in updated
            if (row := repository.get_resource(conn, resource_id)) is not None
        ]
        write_log(
            conn,
            content=resource_logs.batch(
                sample, data, total=len(updated), codes=codes, skipped=len(skipped)
            ),
        )
    return {"updated": updated, "skipped": skipped}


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
        validation.ensure_type(conn, data["type_id"])
    validation.ensure_references(conn, data.get("author_id"), data.get("correction_id"))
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


def _resolve_parent(
    conn: sqlite3.Connection,
    parent_id: int | None,
    file_path: str | None,
    type_id: int | None = None,
) -> Mapping[str, Any] | None:
    """二级资源：父级存在、不是单文件、最多两级、落在父目录内、类型不越级（R-004/R-014/R-016）。"""
    if parent_id is None:
        return None
    parent = repository.get_resource(conn, parent_id)
    if parent is None:
        raise ValidationError(f"父资源不存在: {parent_id}")
    resolved = cast("Mapping[str, Any]", parent)
    validation.ensure_child_placement(conn, resolved, type_id, file_path)
    return resolved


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
