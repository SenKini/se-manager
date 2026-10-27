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
from se_manager.features.archive.application import (
    context,
    labels,
    precheck,
    replacement,
    writer,
)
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
    """逐条先只读预检、再独立事务写入：一条失败只回滚该条并写 WARN（R-006）。"""
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for index, item in enumerate(inputs):
        with database.session() as conn:
            report = precheck.check_items(
                conn, source=source, items=[item], data_dir=data_dir, archive_dir=archive_dir
            )
        check = report.items[0]
        if not check.ok or check.resolved is None:
            _report_failure(database, source, index, item, str(check.reason), failed)
            continue
        try:
            with database.transaction() as conn:
                succeeded.append(_archive(conn, source, item, check.resolved, data_dir))
        except _ARCHIVE_ERRORS as error:
            _report_failure(database, source, index, item, str(error), failed)
    return succeeded, failed


def _prepared(item: models.ArchiveItemInput, resolved: precheck.Resolved) -> writer.Prepared:
    return writer.Prepared(
        title=models.require_title(item.title, resolved.source),
        type_id=resolved.type_id,
        author_id=item.author_id,
        correction_id=item.correction_id,
        alias=item.alias,
        date=resolved.date,
        remark=item.remark,
        cover_path=item.cover_path,
        extras=item.extras,
        children=item.children,
    )


def _archive(
    conn: sqlite3.Connection,
    source: str,
    item: models.ArchiveItemInput,
    resolved: precheck.Resolved,
    data_dir: Path,
) -> dict[str, Any]:
    """写入一条归档：搬文件 + 建资源（下载来源顺带把状态改成 103）。"""
    detail = writer.archive_one(
        conn,
        resolved.source,
        _prepared(item, resolved),
        data_dir,
        labels.source_log_label(source),
    )
    if resolved.download_id is None:
        return detail
    repository.update_download_status(conn, resolved.download_id, STATUS_ARCHIVED)
    write_log(
        conn,
        content=entry(
            f"下载记录已归档：{resolved.url}",
            before=[field("状态", _status_ref(STATUS_DOWNLOADED))],
            after=[
                field("状态", _status_ref(STATUS_ARCHIVED)),
                field("资源", f"{detail['code']} {detail['title']}"),
                field("已下载路径", resolved.source),
            ],
        ),
    )
    return {**detail, "download_id": resolved.download_id, "url": resolved.url}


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
