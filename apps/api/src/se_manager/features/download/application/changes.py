"""下载记录编辑日志：把字段差异渲染成「执行前 / 执行后」两段明细。"""

from __future__ import annotations

from typing import Any

from se_manager.core.logfmt import changed, display, ref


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
) -> tuple[list[str], list[str]]:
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
    old_rows: list[str] = []
    new_rows: list[str] = []
    for name, label_text in labels.items():
        old_value = shown(before, name)
        new_value = shown(after, name)
        if display(old_value) == display(new_value):
            continue
        old_row, new_row = changed(label_text, old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    if current_status != target_status:
        old_row, new_row = changed(
            "状态",
            ref(before.get("status_label"), before.get("status_key")),
            ref(after.get("status_label"), after.get("status_key")),
        )
        old_rows.append(old_row)
        new_rows.append(new_row)
    return old_rows, new_rows
