"""下载记录行的导入校验：链接、状态、类型与日期（预检与写入同一套规则）。"""

from __future__ import annotations

from typing import Any

from se_manager.features.download.domain import models as download_models
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.application.preflight.context import Context


def download_row(
    context: Context, values: dict[str, Any], extras: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    del extras  # 下载记录没有扩展字段
    lookups = context.lookups
    issues: list[str] = []
    url = _normalized(download_models.normalize_url, values.get("url"), issues)
    status_id = _status_id(context, values.get("status"), issues)
    type_label = common.text(values.get("type"))
    type_id = lookups.resource_types.get(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    data = {
        "url": url,
        "author": _limited(values.get("author"), download_models.MAX_AUTHOR_LENGTH, "作者", issues),
        "type_id": type_id,
        "date": _normalized(download_models.normalize_date, values.get("date"), issues),
        "unzip_code": _limited(
            values.get("unzip_code"), download_models.MAX_CODE_LENGTH, "解压码", issues
        ),
        "extraction_code": _limited(
            values.get("extraction_code"), download_models.MAX_CODE_LENGTH, "提取码", issues
        ),
        "download_status_id": status_id,
        "remark": _limited(values.get("remark"), download_models.MAX_REMARK_LENGTH, "备注", issues),
    }
    return data, [], issues


def _status_id(context: Context, raw: Any, issues: list[str]) -> int | None:
    """状态列只有「未下载 / 已下载」；留空返回 None，写入侧沿用库中状态或落为未下载。"""
    label = common.text(raw)
    if label is None:
        return None
    declared = context.lookups.download_statuses.get(label)
    if declared is None:
        issues.append(f"下载状态不存在：{label}")
    return declared


def _normalized(normalize: Any, raw: Any, issues: list[str]) -> Any:
    """把领域层的抛错式校验转成「收集原因」式，保证预检只报错不抛。"""
    try:
        return normalize(raw)
    except download_models.DownloadValidationError as exc:
        issues.append(str(exc))
        return None


def _limited(raw: Any, limit: int, label: str, issues: list[str]) -> str | None:
    try:
        return download_models.normalize_text(raw, limit=limit, label=label)
    except download_models.DownloadValidationError as exc:
        issues.append(str(exc))
        return None
