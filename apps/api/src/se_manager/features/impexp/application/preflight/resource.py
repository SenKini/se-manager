"""资源行的导入校验：编号、类型、作者/修正情况、日期、父级与扩展字段。"""

from __future__ import annotations

from typing import Any

from se_manager.features.field.domain.models import FieldValidationError, parse_value
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context


def resource_row(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    lookups = context.lookups
    issues: list[str] = []
    code = common.text(values.get("code"))
    title = common.text(values.get("title"))
    if title is None:
        issues.append("标题不能为空")
    existing = lookups.resources.get(code) if code else None
    type_label = common.text(values.get("type"))
    type_id = lookups.resource_types.get(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    if type_id is None and existing is not None:
        type_id = int(existing["type_id"]) if existing.get("type_id") else None
    if type_id is None and existing is None:
        issues.append("新资源必须填写类型")
    author_id = common.resolve(lookups.authors, values.get("author"), "作者", issues)
    correction_id = common.resolve(
        lookups.corrections, values.get("correction"), "修正情况", issues
    )
    date = common.text(values.get("date"))
    if date and not common.valid_date(date):
        issues.append(f"日期不是 YYYY-MM-DD：{date}")
    parent_code = common.text(values.get("parent_code"))
    known_parent = parent_code in context.file_codes or parent_code in lookups.resources
    if parent_code and not known_parent:
        issues.append(f"父资源编号不存在：{parent_code}")
    extra_payload = extras_payload(context, type_id, extras, issues)
    data = {
        "code": code,
        "title": title,
        "alias": common.text(values.get("alias")),
        "type_id": type_id,
        "author_id": author_id,
        "correction_id": correction_id,
        "date": date,
        "file_path": common.text(values.get("file_path")),
        "cover_path": common.text(values.get("cover_path")),
        "remark": common.text(values.get("remark")),
        "parent_code": parent_code,
    }
    return data, extra_payload, issues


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
        body = common.text(raw)
        if body is None:
            continue
        definition = definitions.get(label)
        if definition is None:
            issues.append(f"扩展字段不存在或未挂在该类型上：{label}")
            continue
        try:
            value = parse_value(body, str(definition["type"]))
        except FieldValidationError as exc:
            issues.append(f"扩展字段「{label}」：{exc}")
            continue
        payload.append({"field_id": int(definition["id"]), "value": value})
    return payload
