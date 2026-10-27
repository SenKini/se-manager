"""下载记录行的导入校验：链接、状态、路径、类型与日期。"""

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
    url = common.text(values.get("url"))
    if url is None:
        issues.append("链接不能为空")
    status_label = common.text(values.get("status"))
    status_id = lookups.download_statuses.get(status_label) if status_label else None
    if status_label and status_id is None:
        issues.append(f"下载状态不存在：{status_label}")
    status_id = status_id or download_models.STATUS_PENDING
    path = common.text(values.get("path"))
    if status_id == download_models.STATUS_DOWNLOADED:
        try:
            path = download_models.validate_downloaded_path(path)
        except download_models.DownloadValidationError as exc:
            issues.append(str(exc))
    type_label = common.text(values.get("type"))
    type_id = lookups.resource_types.get(type_label) if type_label else None
    if type_label and type_id is None:
        issues.append(f"资源类型不存在：{type_label}")
    date = common.text(values.get("date"))
    if date and not common.valid_date(date):
        issues.append(f"日期不是 YYYY-MM-DD：{date}")
    data = {
        "url": url,
        "author": common.text(values.get("author")),
        "type_id": type_id,
        "date": date,
        "unzip_code": common.text(values.get("unzip_code")),
        "extraction_code": common.text(values.get("extraction_code")),
        "download_status_id": status_id,
        "remark": common.text(values.get("remark")),
        "path": path,
    }
    return data, [], issues
