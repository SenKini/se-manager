"""归档写入：分配编号、搬文件、创建一级/二级资源，任一步失败回滚文件移动。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files
from se_manager.features.resource.application.codes import allocate_code
from se_manager.features.resource.application.commands import create_resource
from se_manager.features.resource.application.type_choices import child_type_id


@dataclass(slots=True, frozen=True)
class Prepared:
    """已解析好默认值的归档条目（下载来源与扫描来源共用）。"""

    title: str
    type_id: int | None
    author_id: int | None
    correction_id: int | None
    alias: str | None
    date: str | None
    remark: str | None
    cover_path: str | None
    extras: tuple[Mapping[str, Any], ...]
    children: tuple[models.ArchiveChildInput, ...] = ()


def archive_one(
    conn: sqlite3.Connection,
    source: Path,
    prepared: Prepared,
    data_dir: Path,
    log_source: str,
) -> dict[str, Any]:
    code = allocate_code(conn, prepared.type_id)
    moved = files.move_into(source, data_dir, code)
    try:
        parent = _create_parent(conn, moved, code, prepared, log_source)
        child_records = _create_children(conn, moved, int(parent["id"]), prepared, log_source)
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


def _create_parent(
    conn: sqlite3.Connection,
    moved: Path,
    code: str,
    prepared: Prepared,
    log_source: str,
) -> dict[str, Any]:
    return create_resource(
        conn,
        code=code,
        title=prepared.title,
        type_id=prepared.type_id,
        author_id=prepared.author_id,
        correction_id=prepared.correction_id,
        alias=prepared.alias,
        date=prepared.date,
        cover_path=prepared.cover_path,
        file_path=str(moved),
        remark=prepared.remark,
        extras=list(prepared.extras) if prepared.extras else None,
        log_source=log_source,
    )


def _create_children(
    conn: sqlite3.Connection,
    moved: Path,
    parent_id: int,
    prepared: Prepared,
    log_source: str,
) -> list[dict[str, Any]]:
    if not prepared.children:
        return []
    if not moved.is_dir():
        raise ArchiveInvalidError("单文件一级资源不能包含二级条目")
    records: list[dict[str, Any]] = []
    for child in prepared.children:
        child_path = moved / child.name
        if not child_path.exists():
            raise models.ArchiveValidationError(f"二级条目不存在: {child.name}")
        detail = _create_child(conn, child_path, parent_id, child, prepared, log_source)
        records.append(
            {
                "resource_id": int(detail["id"]),
                "code": str(detail["code"]),
                "title": str(detail["title"]),
            }
        )
    return records


def _create_child(
    conn: sqlite3.Connection,
    child_path: Path,
    parent_id: int,
    child: models.ArchiveChildInput,
    prepared: Prepared,
    log_source: str,
) -> dict[str, Any]:
    resolved_type = child_type_id(conn, prepared.type_id, child.type_id)
    return create_resource(
        conn,
        code=allocate_code(conn, resolved_type),
        title=models.require_title(child.title, child_path),
        type_id=resolved_type,
        author_id=prepared.author_id if child.author_id is None else child.author_id,
        correction_id=child.correction_id,
        alias=child.alias,
        date=child.date or prepared.date,
        cover_path=child.cover_path,
        file_path=str(child_path),
        remark=child.remark,
        extras=list(child.extras) if child.extras else None,
        parent_id=parent_id,
        log_source=log_source,
    )
