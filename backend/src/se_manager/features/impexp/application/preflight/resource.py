"""资源行的导入校验：编号、类型、作者/修正情况、日期、父级与扩展字段。"""

from __future__ import annotations

from typing import Any

from se_manager.features.field.domain.models import FieldValidationError, parse_value
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context
from se_manager.features.resource.application import checks


def resource_row(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    lookups = context.lookups
    issues: list[str] = []
    code = common.text(values.get("code"))
    title = common.text(values.get("title"))
    existing = lookups.resources.get(code) if code else None
    type_id = _type_id(context, values, existing, issues)
    author_id = common.resolve(lookups.authors, values.get("author"), "作者", issues)
    correction_id = common.resolve(
        lookups.corrections, values.get("correction"), "修正情况", issues
    )
    parent_code = common.text(values.get("parent_code"))
    file_path = common.text(values.get("file_path"))
    parent, has_parent = _parent(context, parent_code, issues)
    date_value = common.date_text(values.get("date"), "日期", issues)
    draft = checks.Draft(
        title=title,
        type_id=type_id,
        author_id=author_id,
        correction_id=correction_id,
        date=date_value,
        file_path=file_path,
    )
    issues.extend(checks.issues(context.conn, draft, root=not has_parent))
    if parent is not None:
        issues.extend(
            checks.child_issues(
                context.conn,
                parent.get("type_id"),
                type_id,
                parent_level=int(parent.get("level") or 0),
                parent_path=parent.get("file_path"),
                child_path=file_path,
                parent_file_type=parent.get("file_type_id"),
            )
        )
    extra_payload = extras_payload(context, type_id, extras, issues)
    return (
        _payload(values, draft, type_id, author_id, correction_id, parent_code),
        extra_payload,
        issues,
    )


def _type_id(
    context: Context, values: dict[str, Any], existing: dict[str, Any] | None, issues: list[str]
) -> int | None:
    """类型列可留空：更新行沿用库中类型，新增行必须填。"""
    type_label = common.text(values.get("type"))
    type_id = context.lookups.resource_types.resolve(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    if type_id is None and existing is not None:
        type_id = int(existing["type_id"]) if existing.get("type_id") else None
    if type_id is None and existing is None:
        issues.append("新资源必须填写类型")
    return type_id


def _payload(
    values: dict[str, Any],
    draft: checks.Draft,
    type_id: int | None,
    author_id: int | None,
    correction_id: int | None,
    parent_code: str | None,
) -> dict[str, Any]:
    return {
        "code": common.text(values.get("code")),
        "title": common.text(draft.title),
        "alias": common.text(values.get("alias")),
        "type_id": type_id,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": common.text(draft.date),
        "file_path": common.text(draft.file_path),
        "cover_path": common.text(values.get("cover_path")),
        "remark": common.text(values.get("remark")),
        "parent_code": parent_code,
    }


def _parent(
    context: Context, parent_code: str | None, issues: list[str]
) -> tuple[dict[str, Any] | None, bool]:
    """父级可能在同一份文件里（还没落库），此时只能判定「有父级」，不查层级与路径。"""
    if parent_code is None:
        return None, False
    row = context.lookups.resources.get(parent_code)
    if row is not None:
        return row, True
    if parent_code in context.file_codes:
        return None, True
    issues.append(f"父资源编号不存在：{parent_code}")
    return None, False


def extras_payload(
    context: Context,
    type_id: int | None,
    extras: dict[str, Any],
    issues: list[str],
) -> list[dict[str, Any]]:
    if not extras or type_id is None:
        return []
    definitions = context.lookups.field_definitions(context.conn, type_id)
    payload: list[dict[str, Any]] = []
    for label, raw in extras.items():
        definition = definitions.get(label)
        if definition is None:
            if common.text(raw) is not None:
                issues.append(f"扩展字段不存在或未挂在该类型上：{label}")
            continue
        field_type = str(definition["type"])
        if field_type == "date":
            body = common.date_text(raw, f"扩展字段「{label}」", issues)
            if body is None:
                continue
        else:
            body = common.text(raw)
            if body is None:
                continue
        try:
            value = parse_value(body, field_type)
        except FieldValidationError as exc:
            issues.append(f"扩展字段「{label}」：{exc}")
            continue
        payload.append({"field_id": int(definition["id"]), "value": value})
    return payload
