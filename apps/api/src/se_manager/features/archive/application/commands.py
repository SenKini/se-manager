"""归档编排：逐条独立事务「校验 → 编号 → 移动 → 写资源 → 改 103 → 日志」，
失败整条回滚并写 WARN（R-006 – R-013）。
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from se_manager.core.db import Database
from se_manager.core.logfmt import entry, field, ref
from se_manager.core.values import optional_text
from se_manager.features.archive.application import context, labels, replacement, writer
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files, repository
from se_manager.features.config.domain.models import DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE
from se_manager.features.download.domain.models import (
    STATUS_ARCHIVED,
    STATUS_DOWNLOADED,
    STATUS_KEYS,
    STATUS_LABELS,
)
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application.errors import ValidationError


def _status_ref(status: int) -> str:
    return ref(STATUS_LABELS[status], STATUS_KEYS[status])


_ARCHIVE_ERRORS = (
    models.ArchiveValidationError,
    files.MoveError,
    ValidationError,
    OSError,
)


def execute_batch(
    database: Database,
    *,
    source: object,
    items: list[Mapping[str, Any]],
    mode: object = models.MODE_INCREMENTAL,
) -> dict[str, Any]:
    """下载来源与扫描来源分开成批，不混批（R-003）。

    mode=replace 时先删掉本次涉及的每个作者名下的全部一级资源（同步删文件），
    再用归档条目整体覆盖（迭代计划第 2 条）。
    """
    normalized_source = models.normalize_source(source)
    normalized_mode = models.normalize_mode(mode)
    if not items:
        raise ArchiveInvalidError("请至少选择一条要归档的条目")
    inputs = [models.ArchiveItemInput.from_mapping(item) for item in items]
    data_dir = context.require_main_dir(database, DIR_TYPE_RESOURCE, "数据目录", "无法归档")
    archive_dir = context.require_main_dir(database, DIR_TYPE_ARCHIVE, "归档目录", "无法扫描归档")
    replaced = (
        replacement.drop_author_resources(database, inputs)
        if normalized_mode == models.MODE_REPLACE
        else 0
    )
    succeeded, failed = _run_items(database, normalized_source, inputs, data_dir, archive_dir)
    _write_summary(database, normalized_source, normalized_mode, replaced, succeeded, failed)
    return {
        "source": normalized_source,
        "mode": normalized_mode,
        "succeeded": len(succeeded),
        "failed": len(failed),
        "replaced": replaced,
        "items": succeeded,
        "errors": failed,
    }


def _write_summary(
    database: Database,
    source: str,
    mode: str,
    replaced: int,
    succeeded: list[dict[str, Any]],
    failed: list[dict[str, Any]],
) -> None:
    before = [field("覆盖删除", f"{replaced} 条")] if mode == models.MODE_REPLACE else []
    with database.transaction() as conn:
        write_log(
            conn,
            content=entry(
                f"归档完成：{labels.source_label(source)}",
                before=before,
                after=[
                    field("模式", labels.mode_label(mode)),
                    field("成功", f"{len(succeeded)} 条"),
                    field("失败", f"{len(failed)} 条"),
                ],
            ),
        )


def _run_items(
    database: Database,
    source: str,
    inputs: list[models.ArchiveItemInput],
    data_dir: Path,
    archive_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """逐条独立事务：一条失败只回滚该条并写 WARN（R-006）。"""
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for index, item in enumerate(inputs):
        try:
            with database.transaction() as conn:
                record = (
                    _archive_download(conn, item, data_dir)
                    if source == models.SOURCE_DOWNLOAD
                    else _archive_scan(conn, item, data_dir, archive_dir)
                )
            succeeded.append(record)
        except _ARCHIVE_ERRORS as error:
            _report_failure(database, source, index, item, str(error), failed)
    return succeeded, failed


def _archive_download(
    conn: sqlite3.Connection, item: models.ArchiveItemInput, data_dir: Path
) -> dict[str, Any]:
    if item.download_id is None:
        raise ArchiveInvalidError("下载来源必须提供 download_id")
    record = repository.get_download_record(conn, item.download_id)
    if record is None:
        raise ArchiveInvalidError(f"下载记录不存在: {item.download_id}")
    status = int(record["download_status_id"])
    if status == STATUS_ARCHIVED:
        raise ArchiveInvalidError("该下载记录已经是「已归档」状态")
    if status != STATUS_DOWNLOADED:
        raise ArchiveInvalidError("只有「待归档」状态的下载记录才能归档")
    raw_path = str(record.get("path") or "").strip()
    if not raw_path:
        raise ArchiveInvalidError("下载记录没有填写已下载路径")
    source = models.normalize_path(raw_path)
    if not source.exists():
        raise models.ArchiveValidationError(f"源路径不存在: {source}")
    detail = writer.archive_one(
        conn,
        source,
        writer.Prepared(
            title=models.require_title(item.title, source),
            type_id=item.type_id or labels.optional_int(record.get("type_id")),
            author_id=item.author_id,
            correction_id=item.correction_id,
            date=item.date or optional_text(record.get("date"), strip=True),
            remark=item.remark,
            cover_path=item.cover_path,
            extras=item.extras,
        ),
        data_dir,
        labels.source_log_label(models.SOURCE_DOWNLOAD),
    )
    repository.update_download_status(conn, int(record["id"]), STATUS_ARCHIVED)
    write_log(
        conn,
        content=entry(
            f"下载记录已归档：{record['url']}",
            before=[field("状态", _status_ref(STATUS_DOWNLOADED))],
            after=[
                field("状态", _status_ref(STATUS_ARCHIVED)),
                field("资源", f"{detail['code']} {detail['title']}"),
                field("作者", record.get("author")),
                field("已下载路径", record.get("path")),
            ],
        ),
    )
    return {**detail, "download_id": int(record["id"]), "url": str(record["url"])}


def _archive_scan(
    conn: sqlite3.Connection,
    item: models.ArchiveItemInput,
    data_dir: Path,
    archive_dir: Path,
) -> dict[str, Any]:
    if not item.path:
        raise ArchiveInvalidError("扫描来源必须提供源路径")
    source = models.normalize_path(item.path)
    if not models.is_within(source, archive_dir):
        raise ArchiveInvalidError(f"扫描来源必须位于归档主目录内: {source}")
    if not source.exists():
        raise models.ArchiveValidationError(f"源路径不存在: {source}")
    return writer.archive_one(
        conn,
        source,
        writer.Prepared(
            title=models.require_title(item.title, source),
            type_id=item.type_id,
            author_id=item.author_id,
            correction_id=item.correction_id,
            date=item.date,
            remark=item.remark,
            cover_path=item.cover_path,
            extras=item.extras,
            children=item.children,
        ),
        data_dir,
        labels.source_log_label(models.SOURCE_SCAN),
    )


def _report_failure(
    database: Database,
    source: str,
    index: int,
    item: models.ArchiveItemInput,
    reason: str,
    failed: list[dict[str, Any]],
) -> None:
    failed.append({"index": index, "title": labels.label(item), "reason": reason})
    with database.transaction() as conn:
        write_log(
            conn,
            type="WARN",
            content=entry(
                f"归档失败：{labels.label(item)}",
                after=[
                    field("来源", labels.source_log_label(source)),
                    field("原因", reason),
                ],
            ),
        )
