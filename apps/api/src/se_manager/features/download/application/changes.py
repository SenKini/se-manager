"""下载记录编辑日志：把字段差异渲染成统一的中文明细行。"""

from __future__ import annotations

from typing import Any

from se_manager.core.logfmt import change, display, ref


def shown(detail: dict[str, Any], name: str) -> object:
    if name == "type_id":
        return ref(detail.get("type_label"), detail.get("type_key"))
    if name == "download_status_id":
        return ref(detail.get("status_label"), detail.get("status_key"))
    return detail.get(name)


def diff_parts(
    before: dict[str, Any],
    after: dict[str, Any],
    current_status: int,
    target_status: int,
) -> list[str]:
    labels = {
        "url": "链接",
        "author": "作者",
        "type_id": "类型",
        "date": "日期",
        "unzip_code": "解压码",
        "extraction_code": "提取码",
        "remark": "备注",
        "path": "已下载路径",
    }
    parts = [
        change(label_text, shown(before, field), shown(after, field))
        for field, label_text in labels.items()
        if display(shown(before, field)) != display(shown(after, field))
    ]
    if current_status != target_status:
        parts.append(
            change(
                "状态",
                ref(before.get("status_label"), before.get("status_key")),
                ref(after.get("status_label"), after.get("status_key")),
            )
        )
    return parts
