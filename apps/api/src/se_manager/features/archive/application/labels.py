"""归档日志与提示用的文案助手。"""

from __future__ import annotations

from pathlib import Path

from se_manager.features.archive.domain import models


def label(item: models.ArchiveItemInput) -> str:
    if item.title:
        return item.title
    if item.path:
        return Path(item.path).name
    if item.download_id is not None:
        return f"下载记录 {item.download_id}"
    return "未命名条目"


def source_label(source: str) -> str:
    return "下载记录" if source == models.SOURCE_DOWNLOAD else "目录扫描"


def source_log_label(source: str) -> str:
    """资源新增日志里的来源：手动新增之外的归档路径要能区分开。"""
    return f"归档 · {source_label(source)}"


def mode_label(mode: str) -> str:
    return "覆盖" if mode == models.MODE_REPLACE else "增量"


def optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError:
        return None
