"""归档日志与提示用的文案助手。"""

from __future__ import annotations

from pathlib import Path

from se_manager.core.logfmt import field
from se_manager.features.archive.domain import models

# 资源新增日志里的来源固定是目录扫描（下载记录已不参与归档）。
ARCHIVE_LOG_SOURCE = "归档 · 目录扫描"


def label(item: models.ArchiveItemInput) -> str:
    if item.title:
        return item.title
    if item.path:
        return Path(item.path).name
    return "未命名条目"


def mode_label(mode: str) -> str:
    return "覆盖" if mode == models.MODE_REPLACE else "增量"


def summary_fields(mode: str, succeeded: int, failed: int, pruned: int) -> list[str]:
    """归档完成日志的「执行后」段：清理空目录只有真清掉了才出现一行。"""
    rows = [
        field("模式", mode_label(mode)),
        field("成功", f"{succeeded} 条"),
        field("失败", f"{failed} 条"),
    ]
    if pruned:
        rows.append(field("清理空目录", f"{pruned} 个"))
    return rows
