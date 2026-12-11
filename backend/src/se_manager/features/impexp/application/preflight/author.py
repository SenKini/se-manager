"""作者行的导入校验：名称、收藏状态、截至日期与作者类型多值。"""

from __future__ import annotations

from typing import Any

from se_manager.features.author.domain import models as author_models
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context


def author_row(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    del extras  # 作者没有扩展字段
    lookups = context.lookups
    issues: list[str] = []
    name = _normalized(author_models.normalize_name, values.get("name"), issues)
    favorite_id = common.resolve(
        lookups.favorite_statuses, values.get("favorite_status"), "收藏状态", issues
    )
    deadline = common.date_text(values.get("deadline"), "截至日期", issues)
    remark = _normalized(author_models.normalize_remark, values.get("remark"), issues)
    type_ids = common.resolve_many(lookups.author_types, values.get("types"), "作者类型", issues)
    data = {
        "name": name,
        "favorite_status_id": favorite_id,
        "deadline": deadline,
        "remark": remark,
        "type_ids": type_ids,
    }
    return data, [], issues


def _normalized(normalize: Any, raw: Any, issues: list[str]) -> Any:
    """把领域层的抛错式校验转成「收集原因」式，保证预检只报错不抛。"""
    try:
        return normalize(raw)
    except author_models.AuthorValidationError as exc:
        issues.append(str(exc))
        return None
