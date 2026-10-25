"""归档编排：逐条独立事务「校验 → 编号 → 移动 → 写资源 → 改 103 → 日志」，
失败整条回滚并写 WARN（R-006 – R-013）。
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from se_manager.core.db import Database
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files, repository
from se_manager.features.config.application import queries as config_queries
from se_manager.features.config.domain.models import DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE
from se_manager.features.download.domain.models import STATUS_ARCHIVED, STATUS_DOWNLOADED
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application.codes import allocate_code
from se_manager.features.resource.application.commands import create_resource
from se_manager.features.resource.application.errors import ValidationError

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
) -> dict[str, Any]:
    """下载来源与扫描来源分开成批，不混批（R-003）。"""
    normalized_source = models.normalize_source(source)
    if not items:
        raise ArchiveInvalidError("请至少选择一条要归档的条目")
    inputs = [models.ArchiveItemInput.from_mapping(item) for item in items]
    data_dir = _require_main_dir(database, DIR_TYPE_RESOURCE, "数据目录", "无法归档")
    archive_dir = _require_main_dir(database, DIR_TYPE_ARCHIVE, "归档目录", "无法扫描归档")
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for index, item in enumerate(inputs):
        try:
            with database.transaction() as conn:
                record = (
                    _archive_download(conn, item, data_dir)
                    if normalized_source == models.SOURCE_DOWNLOAD
                    else _archive_scan(conn, item, data_dir, archive_dir)
                )
            succeeded.append(record)
        except _ARCHIVE_ERRORS as error:
            _report_failure(database, normalized_source, index, item, str(error), failed)
    with database.transaction() as conn:
        write_log(
            conn,
            content=(
                f"归档完成（{_source_label(normalized_source)}）："
                f"成功 {len(succeeded)} 条，失败 {len(failed)} 条"
            ),
        )
    return {
        "source": normalized_source,
        "succeeded": len(succeeded),
        "failed": len(failed),
        "items": succeeded,
        "errors": failed,
    }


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
    detail = _archive_one(
        conn,
        source,
        title=models.require_title(item.title, source),
        type_id=item.type_id or _optional_int(record.get("type_id")),
        author_id=item.author_id,
        correction_id=item.correction_id,
        date=item.date or _optional_text(record.get("date")),
        remark=item.remark,
        children=(),
        data_dir=data_dir,
    )
    repository.update_download_status(conn, int(record["id"]), STATUS_ARCHIVED)
    write_log(conn, content=f"归档下载记录：{record['url']} → {detail['code']}")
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
    detail = _archive_one(
        conn,
        source,
        title=models.require_title(item.title, source),
        type_id=item.type_id,
        author_id=item.author_id,
        correction_id=item.correction_id,
        date=item.date,
        remark=item.remark,
        children=item.children,
        data_dir=data_dir,
    )
    write_log(conn, content=f"归档扫描条目：{source.name} → {detail['code']}")
    return detail


def _archive_one(
    conn: sqlite3.Connection,
    source: Path,
    *,
    title: str,
    type_id: int | None,
    author_id: int | None,
    correction_id: int | None,
    date: str | None,
    remark: str | None,
    children: tuple[models.ArchiveChildInput, ...],
    data_dir: Path,
) -> dict[str, Any]:
    code = allocate_code(conn, type_id)
    moved = files.move_into(source, data_dir, code)
    try:
        parent = create_resource(
            conn,
            code=code,
            title=title,
            type_id=type_id,
            author_id=author_id,
            correction_id=correction_id,
            date=date,
            file_path=str(moved),
            remark=remark,
        )
        child_records = _create_children(
            conn,
            moved,
            int(parent["id"]),
            type_id=type_id,
            author_id=author_id,
            date=date,
            children=children,
        )
    except BaseException:
        files.move_back(moved, source)
        raise
    return {
        "resource_id": int(parent["id"]),
        "code": str(parent["code"]),
        "title": str(parent["title"]),
        "file_path": str(moved),
        "children": child_records,
    }


def _create_children(
    conn: sqlite3.Connection,
    moved: Path,
    parent_id: int,
    *,
    type_id: int | None,
    author_id: int | None,
    date: str | None,
    children: tuple[models.ArchiveChildInput, ...],
) -> list[dict[str, Any]]:
    if not children:
        return []
    if not moved.is_dir():
        raise ArchiveInvalidError("单文件一级资源不能包含二级条目")
    records: list[dict[str, Any]] = []
    for child in children:
        child_path = moved / child.name
        if not child_path.exists():
            raise models.ArchiveValidationError(f"二级条目不存在: {child.name}")
        child_type = child.type_id or type_id
        child_code = allocate_code(conn, child_type)
        detail = create_resource(
            conn,
            code=child_code,
            title=models.require_title(child.title, child_path),
            type_id=child_type,
            author_id=author_id if child.author_id is None else child.author_id,
            date=child.date or date,
            file_path=str(child_path),
            remark=child.remark,
            parent_id=parent_id,
        )
        records.append(
            {
                "resource_id": int(detail["id"]),
                "code": str(detail["code"]),
                "title": str(detail["title"]),
            }
        )
    return records


def _report_failure(
    database: Database,
    source: str,
    index: int,
    item: models.ArchiveItemInput,
    reason: str,
    failed: list[dict[str, Any]],
) -> None:
    failed.append({"index": index, "title": _label(item), "reason": reason})
    with database.transaction() as conn:
        write_log(conn, type="WARN", content=f"归档失败：{_label(item)}；原因：{reason}")


def _label(item: models.ArchiveItemInput) -> str:
    if item.title:
        return item.title
    if item.path:
        return Path(item.path).name
    if item.download_id is not None:
        return f"下载记录 {item.download_id}"
    return "未命名条目"


def _source_label(source: str) -> str:
    return "下载记录" if source == models.SOURCE_DOWNLOAD else "目录扫描"


def _require_main_dir(database: Database, type_id: int, label: str, action: str) -> Path:
    with database.session() as conn:
        try:
            directory = config_queries.main_dir(conn, type_id)
        except Exception as error:
            raise ArchiveInvalidError(
                f"{action}：还没有设置{label}主目录，请先到目录配置里指定"
            ) from error
    return Path(str(directory["path"]))


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError:
        return None


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
