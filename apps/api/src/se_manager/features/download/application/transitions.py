"""下载记录状态流转：批量 101→102 与手动 102→103（R-026 / 迭代第 4 条）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.core.logfmt import ref
from se_manager.features.download.application import logs
from se_manager.features.download.application.errors import DownloadValidationError
from se_manager.features.download.domain import models
from se_manager.features.download.infrastructure import repository


def promote_downloads(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    """批量推进 101→102：任一条不合规则整批不改（R-026）。"""
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise DownloadValidationError("请选择要标记为待归档的记录")
    records = {record_id: repository.get_record(conn, record_id) for record_id in wanted}
    rejected = [
        {"id": record_id, "url": "", "reason": "下载记录不存在"}
        for record_id, record in records.items()
        if record is None
    ]
    accepted: list[int] = []
    for record_id, record in records.items():
        if record is None:
            continue
        reason = _promote_reason(record)
        if reason is not None:
            rejected.append({"id": record_id, "url": str(record["url"]), "reason": reason})
            continue
        accepted.append(record_id)
    if rejected:
        return {"promoted": 0, "rejected": rejected}
    for record_id in accepted:
        repository.update_record(conn, record_id, {"download_status_id": models.STATUS_DOWNLOADED})
    logs.status_changed(
        conn,
        "标记待归档",
        _urls(records, accepted),
        before_status=_status_ref(models.STATUS_PENDING),
        after_status=_status_ref(models.STATUS_DOWNLOADED),
    )
    return {"promoted": len(accepted), "rejected": []}


def archive_downloads(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    """批量 102→103：手动把待归档的记录标记为已归档。"""
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise DownloadValidationError("请选择要标记为已归档的记录")
    records = {record_id: repository.get_record(conn, record_id) for record_id in wanted}
    rejected = [
        {"id": record_id, "url": "", "reason": "下载记录不存在"}
        for record_id, record in records.items()
        if record is None
    ]
    accepted: list[int] = []
    for record_id, record in records.items():
        if record is None:
            continue
        if int(record["download_status_id"]) != models.STATUS_DOWNLOADED:
            rejected.append(
                {
                    "id": record_id,
                    "url": str(record["url"]),
                    "reason": "只有「待归档」的记录可以手动标记为已归档",
                }
            )
            continue
        accepted.append(record_id)
    if rejected:
        return {"archived": 0, "rejected": rejected}
    for record_id in accepted:
        repository.update_record(conn, record_id, {"download_status_id": models.STATUS_ARCHIVED})
    logs.status_changed(
        conn,
        "标记已归档",
        _urls(records, accepted),
        before_status=_status_ref(models.STATUS_DOWNLOADED),
        after_status=_status_ref(models.STATUS_ARCHIVED),
    )
    return {"archived": len(accepted), "rejected": []}


def _status_ref(status: int) -> str:
    return ref(models.STATUS_LABELS[status], models.STATUS_KEYS[status])


def _urls(records: dict[int, dict[str, Any] | None], ids: Iterable[int]) -> list[str]:
    urls: list[str] = []
    for record_id in ids:
        record = records.get(record_id)
        if record is not None:
            urls.append(str(record["url"]))
    return urls


def _promote_reason(record: dict[str, Any]) -> str | None:
    status = int(record["download_status_id"])
    if status == models.STATUS_DOWNLOADED:
        return "状态已是「待归档」，不能重复推进"
    if status == models.STATUS_ARCHIVED:
        return "状态已是「已归档」，不能重复推进"
    try:
        models.validate_downloaded_path(record.get("path"))
    except models.DownloadValidationError as error:
        return str(error)
    return None
