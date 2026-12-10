"""下载记录状态变更：批量在「未下载 / 已下载」之间标记（R-026）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.core.logfmt import ref
from se_manager.features.download.application import logs
from se_manager.features.download.application.errors import DownloadValidationError
from se_manager.features.download.domain import models
from se_manager.features.download.infrastructure import repository


def set_status(conn: sqlite3.Connection, ids: Iterable[int], status_id: object) -> dict[str, Any]:
    """批量标记状态：缺记录时整批不改；已在目标状态的记录按无需变更处理。

    只有两种状态，误标一条可以直接标回来，所以这里不做单向限制。
    """
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise DownloadValidationError("请选择要标记的下载记录")
    target = models.normalize_status(status_id, default=None)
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
        if record is not None and int(record["download_status_id"]) != target
    ]
    for record_id in changed:
        repository.update_record(conn, record_id, {"download_status_id": target})
    if changed:
        logs.status_changed(
            conn,
            _action(target),
            _urls(records, changed),
            before_status=_status_ref(_other(target)),
            after_status=_status_ref(target),
        )
    return {"updated": len(changed), "rejected": []}


def _action(target: int) -> str:
    return "标记已下载" if target == models.STATUS_DOWNLOADED else "标记未下载"


def _other(status: int) -> int:
    return (
        models.STATUS_UNDOWNLOADED
        if status == models.STATUS_DOWNLOADED
        else models.STATUS_DOWNLOADED
    )


def _status_ref(status: int) -> str:
    return ref(models.STATUS_LABELS[status], models.STATUS_KEYS[status])


def _urls(records: dict[int, dict[str, Any] | None], ids: Iterable[int]) -> list[str]:
    urls: list[str] = []
    for record_id in ids:
        record = records.get(record_id)
        if record is not None:
            urls.append(str(record["url"]))
    return urls
