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

    mode=replace 时先在同一个事务里「暂存旧文件 → 删旧行 → 写入新归档」，
    任一条预检不通过就整批不动（R-004）。
    """
    normalized_source = models.normalize_source(source)
    normalized_mode = models.normalize_mode(mode)
    if not items:
        raise ArchiveInvalidError("请至少选择一条要归档的条目")
    inputs = [models.ArchiveItemInput.from_mapping(item) for item in items]
    data_dir = context.require_main_dir(database, DIR_TYPE_RESOURCE, "数据目录", "无法归档")
    archive_dir = context.require_main_dir(database, DIR_TYPE_ARCHIVE, "归档目录", "无法扫描归档")
    if normalized_mode == models.MODE_REPLACE:
        return _execute_replace(database, normalized_source, inputs, data_dir, archive_dir)
    succeeded, failed, pruned = _run_items(
        database, normalized_source, inputs, data_dir, archive_dir
    )
    _write_summary(database, normalized_source, normalized_mode, 0, succeeded, failed, pruned)
    return _result(normalized_source, normalized_mode, 0, succeeded, failed)


def _result(
    source: str,
    mode: str,
    replaced: int,
    succeeded: list[dict[str, Any]],
    failed: list[dict[str, Any]],
    *,
    aborted: bool = False,
) -> dict[str, Any]:
    return {
        "source": source,
        "mode": mode,
        "succeeded": len(succeeded),
        "failed": len(failed),
        "replaced": replaced,
        "aborted": aborted,
        "items": succeeded,
        "errors": failed,
    }


def _execute_replace(
    database: Database,
    source: str,
    inputs: list[models.ArchiveItemInput],
    data_dir: Path,
    archive_dir: Path,
) -> dict[str, Any]:
    """覆盖归档：先全量预检，全通过才在单个事务里动手；任一条不通过就什么都不做。"""
    if any(item.author_id is None for item in inputs):
        raise ArchiveInvalidError("覆盖归档要求每条都选择作者")
    with database.session() as conn:
        report = precheck.check_items(
            conn, source=source, items=inputs, data_dir=data_dir, archive_dir=archive_dir
        )
    if not report.ok:
        failed = report.failures()
        _warn_aborted(database, source, failed)
        return _result(source, models.MODE_REPLACE, 0, [], failed, aborted=True)
    staged = None
    succeeded: list[dict[str, Any]] = []
    placed: list[tuple[Path, Path]] = []
    pruned = 0
    try:
        with database.transaction() as conn:
            dropped = replacement.drop_author_resources(conn, inputs, data_dir)
            staged = dropped.staged
            for item, issue in zip(inputs, report.items, strict=True):
                if issue.resolved is None:
                    raise ArchiveInvalidError(f"预检结果缺失: {issue.title}")
                record, cleaned = _archive(
                    conn, source, item, issue.resolved, data_dir, archive_dir
                )
                succeeded.append(record)
                pruned += cleaned
                placed.append((Path(str(record["file_path"])), issue.resolved.source))
    except BaseException:
        _undo_moves(placed)
        if staged is not None:
            staged.restore()
        raise
    if staged is not None:
        staged.discard()
    replaced = dropped.deleted
    _write_summary(database, source, models.MODE_REPLACE, replaced, succeeded, [], pruned)
    return _result(source, models.MODE_REPLACE, replaced, succeeded, [])


def _undo_moves(placed: list[tuple[Path, Path]]) -> None:
    """整批失败时把已经搬进数据目录的条目放回源位置（数据库回滚不搬文件）。"""
    for moved, original in reversed(placed):
        try:
            files.move_back(moved, original)
        except files.MoveError:
            continue


def _warn_aborted(database: Database, source: str, failed: list[dict[str, Any]]) -> None:
    for item in failed:
        with database.transaction() as conn:
            write_log(
                conn,
                type="WARN",
                content=entry(
                    f"归档失败：{item['title']}",
                    after=[
                        field("来源", labels.source_log_label(source)),
                        field("原因", str(item["reason"])),
                    ],
                ),
            )


def _write_summary(
    database: Database,
    source: str,
    mode: str,
    replaced: int,
    succeeded: list[dict[str, Any]],
    failed: list[dict[str, Any]],
    pruned: int,
) -> None:
    before = [field("覆盖删除", f"{replaced} 条")] if mode == models.MODE_REPLACE else []
    after = labels.summary_fields(mode, len(succeeded), len(failed), pruned)
    with database.transaction() as conn:
        write_log(
            conn,
            content=entry(
                f"归档完成：{labels.source_label(source)}",
                before=before,
                after=after,
            ),
        )


def _run_items(
    database: Database,
    source: str,
    inputs: list[models.ArchiveItemInput],
    data_dir: Path,
    archive_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    """逐条先只读预检、再独立事务写入：一条失败只回滚该条并写 WARN（R-006）。

    第三个返回值是顺手清理掉的空源目录数，交给 `_write_summary` 记进汇总日志。
    """
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    pruned = 0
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
                record, cleaned = _archive(
                    conn, source, item, check.resolved, data_dir, archive_dir
                )
                succeeded.append(record)
                pruned += cleaned
        except _ARCHIVE_ERRORS as error:
            _report_failure(database, source, index, item, str(error), failed)
    return succeeded, failed, pruned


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
    archive_dir: Path,
) -> tuple[dict[str, Any], int]:
    """写入一条归档：搬文件 + 建资源（下载来源顺带把状态改成 103）。

    返回（资源详情，清理掉的空源目录数）。源目录搬空后顺手删掉，只清一层，
    两个主目录受 `protected` 保护，绝不删。
    """
    detail = writer.archive_one(
        conn,
        resolved.source,
        _prepared(item, resolved),
        data_dir,
        labels.source_log_label(source),
    )
    pruned = int(files.prune_empty_dir(resolved.source.parent, protected=(data_dir, archive_dir)))
    if resolved.download_id is None:
        return detail, pruned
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
    return {**detail, "download_id": resolved.download_id, "url": resolved.url}, pruned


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
