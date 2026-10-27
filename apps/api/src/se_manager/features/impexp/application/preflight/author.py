"""作者行的导入校验：名称、收藏状态、截至日期与作者类型多值。"""

from __future__ import annotations

import re
from typing import Any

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
    name = common.text(values.get("name"))
    if name is None:
        issues.append("名称不能为空")
    favorite_label = common.text(values.get("favorite_status"))
    favorite_id = favorite_id_of(lookups, favorite_label, issues)
    deadline = common.text(values.get("deadline"))
    if deadline and not common.valid_date(deadline):
        issues.append(f"截至日期不是 YYYY-MM-DD：{deadline}")
    type_ids = _type_ids(lookups, common.text(values.get("types")) or "", issues)
    data = {
        "name": name,
        "favorite_status_id": favorite_id,
        "deadline": deadline,
        "remark": common.text(values.get("remark")),
        "type_ids": type_ids,
    }
    return data, [], issues


def _type_ids(lookups: lookup_module.Lookups, raw_types: str, issues: list[str]) -> list[int]:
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
