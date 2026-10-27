"""作者行的导入校验：名称、收藏状态、截至日期与作者类型多值。"""

from __future__ import annotations

import re
from typing import Any

from se_manager.features.author.domain import models as author_models
from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context

_TYPE_SEPARATOR = re.compile(r"[、,，;；]")


def author_row(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    del extras  # 作者没有扩展字段
    lookups = context.lookups
    issues: list[str] = []
    name = _normalized(author_models.normalize_name, values.get("name"), issues)
    favorite_id = favorite_id_of(lookups, common.text(values.get("favorite_status")), issues)
    deadline = _normalized(author_models.normalize_deadline, values.get("deadline"), issues)
    remark = _normalized(author_models.normalize_remark, values.get("remark"), issues)
    type_ids = _type_ids(lookups, common.text(values.get("types")) or "", issues)
    data = {
        "name": name,
        "favorite_status_id": favorite_id,
        "deadline": deadline,
        "remark": remark,
        "type_ids": type_ids,
    }
    return data, [], issues


def _type_ids(lookups: lookup_module.Lookups, raw_types: str, issues: list[str]) -> list[int]:
    """作者类型只认字典大类「资源类型」的直接子项（201–205），多值用中英文标点分隔。"""
    type_ids: list[int] = []
    for label in (part.strip() for part in _TYPE_SEPARATOR.split(raw_types)):
        if not label:
            continue
        type_id = lookups.author_types.get(label)
        if type_id is None:
            issues.append(f"作者类型不存在：{label}")
        elif type_id not in type_ids:
            type_ids.append(type_id)
    return type_ids


def favorite_id_of(
    lookups: lookup_module.Lookups, label: str | None, issues: list[str]
) -> int | None:
    if label is None:
        return None
    if label.isdigit():
        value = int(label)
        if value in lookups.favorite_statuses.values():
            return value
    found = lookups.favorite_statuses.get(label)
    if found is None:
        issues.append(f"收藏状态不存在：{label}")
    return found


def _normalized(normalize: Any, raw: Any, issues: list[str]) -> Any:
    """把领域层的抛错式校验转成「收集原因」式，保证预检只报错不抛。"""
    try:
        return normalize(raw)
    except author_models.AuthorValidationError as exc:
        issues.append(str(exc))
        return None
