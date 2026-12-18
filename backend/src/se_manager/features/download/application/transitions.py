"""下载记录状态变更：批量把记录标记为「已下载」（R-026）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.core.logfmt import ref
from se_manager.features.download.application import logs
from se_manager.features.download.domain import models
from se_manager.features.download.infrastructure import repository

ACTION = "标记已下载"


def set_status(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    """批量标记已下载：缺记录时整批不改；已在目标状态的记录按无需变更处理，不重复写日志。"""
    wanted = list(dict.fromkeys(ids))
    records = {record_id: repository.get_record(conn, record_id) for record_id in wanted}
    rejected = [
        {"id": record_id, "url": "", "reason": "下载记录不存在"}
        for record_id, record in records.items()
        if record is None
    ]
    if rejected:
        return {"updated": 0, "rejected": rejected}
    changed = [
        record_id
        for record_id, record in records.items()
        if record is not None and int(record["download_status_id"]) != models.STATUS_DOWNLOADED
    ]
    for record_id in changed:
        repository.update_record(conn, record_id, {"download_status_id": models.STATUS_DOWNLOADED})
    if changed:
        logs.status_changed(
            conn,
            ACTION,
            _urls(records, changed),
            before_status=_status_ref(models.STATUS_UNDOWNLOADED),
            after_status=_status_ref(models.STATUS_DOWNLOADED),
        )
    return {"updated": len(changed), "rejected": []}


def _status_ref(status: int) -> str:
    return ref(models.STATUS_LABELS[status], models.STATUS_KEYS[status])


def _urls(records: dict[int, dict[str, Any] | None], ids: Iterable[int]) -> list[str]:
    urls: list[str] = []
    for record_id in ids:
        record = records.get(record_id)
        if record is not None:
            urls.append(str(record["url"]))
    return urls
