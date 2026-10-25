"""下载记录写用例：新增/编辑/删除与批量推进为待归档（R-023 / R-024 / R-026 / R-027）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from typing import Any

from se_manager.features.download.application import changes, logs, queries
from se_manager.features.download.application.errors import DownloadValidationError
from se_manager.features.download.domain import models
from se_manager.features.download.infrastructure import repository

RESOURCE_TYPE_PARENT_ID = 2


class _Unset:
    """区分「没传该字段」与「传了 null」。"""


UNSET = _Unset()


def create_download(
    conn: sqlite3.Connection,
    *,
    url: object,
    author: object = None,
    type_id: object = None,
    date: object = None,
    unzip_code: object = None,
    extraction_code: object = None,
    download_status_id: object = None,
    remark: object = None,
    path: object = None,
) -> dict[str, Any]:
    status = models.normalize_status(download_status_id)
    if status == models.STATUS_ARCHIVED:
        raise DownloadValidationError("新增记录不能直接是「已归档」状态")
    normalized_path = models.normalize_path(path)
    if status == models.STATUS_DOWNLOADED:
        normalized_path = models.validate_downloaded_path(normalized_path)
    record_id = repository.insert_record(
        conn,
        _create_data(
            conn,
            url=url,
            author=author,
            type_id=type_id,
            date=date,
            unzip_code=unzip_code,
            extraction_code=extraction_code,
            remark=remark,
            status=status,
            path=normalized_path,
        ),
    )
    record = queries.get_detail(conn, record_id)
    logs.created(conn, record)
    return record


def _create_data(
    conn: sqlite3.Connection,
    *,
    url: object,
    author: object,
    type_id: object,
    date: object,
    unzip_code: object,
    extraction_code: object,
    remark: object,
    status: int,
    path: str | None,
) -> dict[str, Any]:
    return {
        "url": models.normalize_url(url),
        "author": models.normalize_text(author, limit=models.MAX_AUTHOR_LENGTH, label="作者"),
        "type_id": _normalize_type_id(conn, type_id),
        "date": models.normalize_date(date),
        "unzip_code": models.normalize_text(
            unzip_code, limit=models.MAX_CODE_LENGTH, label="解压码"
        ),
        "extraction_code": models.normalize_text(
            extraction_code, limit=models.MAX_CODE_LENGTH, label="提取码"
        ),
        "download_status_id": status,
        "remark": models.normalize_text(remark, limit=models.MAX_REMARK_LENGTH, label="备注"),
        "path": path,
    }


def update_download(
    conn: sqlite3.Connection,
    record_id: int,
    *,
    url: object = UNSET,
    author: object = UNSET,
    type_id: object = UNSET,
    date: object = UNSET,
    unzip_code: object = UNSET,
    extraction_code: object = UNSET,
    download_status_id: object = UNSET,
    remark: object = UNSET,
    path: object = UNSET,
) -> dict[str, Any]:
    before = queries.get_detail(conn, record_id)
    if int(before["download_status_id"]) == models.STATUS_ARCHIVED:
        raise DownloadValidationError("已归档的下载记录只读，不能修改")
    data = _payload_data(
        conn,
        url=url,
        author=author,
        type_id=type_id,
        date=date,
        unzip_code=unzip_code,
        extraction_code=extraction_code,
        remark=remark,
        path=path,
    )
    current_status = int(before["download_status_id"])
    target_status = current_status
    if download_status_id is not UNSET:
        target_status = models.normalize_status(download_status_id, default=current_status)
        models.ensure_transition(current_status, target_status)
        data["download_status_id"] = target_status
    if target_status == models.STATUS_DOWNLOADED:
        data["path"] = models.validate_downloaded_path(data.get("path", before["path"]))
    if data:
        repository.update_record(conn, record_id, data)
    after = queries.get_detail(conn, record_id)
    parts = changes.diff_parts(before, after, current_status, target_status)
    logs.edited(conn, str(after["url"]), parts)
    return after


def _payload_data(
    conn: sqlite3.Connection,
    *,
    url: object,
    author: object,
    type_id: object,
    date: object,
    unzip_code: object,
    extraction_code: object,
    remark: object,
    path: object,
) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if url is not UNSET:
        data["url"] = models.normalize_url(url)
    if author is not UNSET:
        data["author"] = models.normalize_text(author, limit=models.MAX_AUTHOR_LENGTH, label="作者")
    if type_id is not UNSET:
        data["type_id"] = _normalize_type_id(conn, type_id)
    if date is not UNSET:
        data["date"] = models.normalize_date(date)
    if unzip_code is not UNSET:
        data["unzip_code"] = models.normalize_text(
            unzip_code, limit=models.MAX_CODE_LENGTH, label="解压码"
        )
    if extraction_code is not UNSET:
        data["extraction_code"] = models.normalize_text(
            extraction_code, limit=models.MAX_CODE_LENGTH, label="提取码"
        )
    if remark is not UNSET:
        data["remark"] = models.normalize_text(remark, limit=models.MAX_REMARK_LENGTH, label="备注")
    if path is not UNSET:
        data["path"] = models.normalize_path(path)
    return data


def delete_downloads(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise DownloadValidationError("请选择要删除的下载记录")
    labels = {
        record_id: str(row["url"])
        for record_id in wanted
        if (row := repository.get_record(conn, record_id)) is not None
    }
    deleted = repository.delete_records(conn, wanted)
    logs.deleted(conn, labels, deleted)
    return {
        "deleted": deleted,
        "skipped": [
            {"id": record_id, "reason": "下载记录不存在"}
            for record_id in wanted
            if record_id not in deleted
        ],
    }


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
    logs.status_changed(conn, "标记待归档", _urls(records, accepted))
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
    logs.status_changed(conn, "标记已归档", _urls(records, accepted))
    return {"archived": len(accepted), "rejected": []}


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


def _normalize_type_id(conn: sqlite3.Connection, value: object) -> int | None:
    if value is None or value == "":
        return None
    type_id = int(str(value))
    row = repository.resource_type_row(conn, type_id)
    if row is None or row["parent_id"] != RESOURCE_TYPE_PARENT_ID:
        raise DownloadValidationError(f"资源类型必须是资源类型下的一级项: {type_id}")
    return type_id
