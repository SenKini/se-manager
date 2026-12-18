"""归档写入：分配编号、搬文件、创建一级/二级资源，任一步失败回滚文件移动与二级改名。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files
from se_manager.features.resource.application import covers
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


@dataclass(slots=True, frozen=True)
class PlannedChild:
    """一条二级条目落盘前的全部决定：编号、改名后的路径、标题、类型（R-017 / D-05）。"""

    path: Path
    code: str
    type_id: int | None
    title: str


def archive_one(
    conn: sqlite3.Connection,
    source: Path,
    prepared: Prepared,
    data_dir: Path,
    log_source: str,
) -> dict[str, Any]:
    code = allocate_code(conn, prepared.type_id)
    # 自动封面必须在搬移/改名前按源路径找：文件改名后就找不到同目录同名图了。
    source_root = source.resolve()
    auto_parent_cover = None if prepared.cover_path is not None else covers.find_auto_cover(source)
    auto_child_covers = _auto_child_covers(source, prepared)
    moved = files.move_into(source, data_dir, code)
    moved_root = moved.resolve()
    try:
        plans = _plan_children(conn, moved, prepared)
        parent_cover = prepared.cover_path
        if parent_cover is None:
            parent_cover = _final_cover(
                auto_parent_cover,
                source_root=source_root,
                moved_root=moved_root,
                prepared=prepared,
                plans=plans,
            )
        parent = _create_parent(
            conn, moved, code, replace(prepared, cover_path=parent_cover), log_source
        )
        child_records = _create_children(
            conn,
            moved,
            int(parent["id"]),
            prepared,
            plans,
            auto_child_covers,
            source_root=source_root,
            moved_root=moved_root,
            log_source=log_source,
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


def _auto_child_covers(source: Path, prepared: Prepared) -> tuple[Path | None, ...]:
    """二级条目的自动封面同样在搬移/改名前按源路径查找。"""
    if not prepared.children or not source.is_dir():
        return tuple(None for _ in prepared.children)
    return tuple(
        None if child.cover_path is not None else covers.find_auto_cover(source / child.name)
        for child in prepared.children
    )


def _final_cover(
    candidate: Path | None,
    *,
    source_root: Path,
    moved_root: Path,
    prepared: Prepared,
    plans: tuple[PlannedChild, ...],
) -> str | None:
    """把重命名前找到的封面换算到归档后的位置；源外的同目录图保持原处。"""
    if candidate is None:
        return None
    try:
        relative = candidate.relative_to(source_root)
    except ValueError:
        return str(candidate.resolve())
    target = (moved_root / relative).resolve()
    for child, planned in zip(prepared.children, plans, strict=True):
        old_child = (moved_root / child.name).resolve()
        if target != old_child and old_child not in target.parents:
            continue
        tail = target.relative_to(old_child)
        return str((planned.path.resolve() / tail).resolve())
    return str(target)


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


def _plan_children(
    conn: sqlite3.Connection, moved: Path, prepared: Prepared
) -> tuple[PlannedChild, ...]:
    if not prepared.children:
        return ()
    if not moved.is_dir():
        raise ArchiveInvalidError("单文件资源不能包含二级资源")
    plans: list[PlannedChild] = []
    for child in prepared.children:
        original = moved / child.name
        if not original.exists():
            raise models.ArchiveValidationError(f"二级条目不存在: {child.name}")
        plans.append(_plan_child(conn, original, moved, prepared, child))
    return tuple(plans)


def _create_children(
    conn: sqlite3.Connection,
    moved: Path,
    parent_id: int,
    prepared: Prepared,
    plans: tuple[PlannedChild, ...],
    auto_covers: tuple[Path | None, ...],
    *,
    source_root: Path,
    moved_root: Path,
    log_source: str,
) -> list[dict[str, Any]]:
    if not prepared.children:
        return []
    records: list[dict[str, Any]] = []
    renamed: list[tuple[Path, str]] = []
    try:
        for child, planned, auto_cover in zip(
            prepared.children, plans, auto_covers, strict=True
        ):
            original = moved / child.name
            if planned.path != original:
                files.rename_path(original, planned.path.name)
                renamed.append((planned.path, original.name))
            cover_path = child.cover_path
            if cover_path is None:
                cover_path = _final_cover(
                    auto_cover,
                    source_root=source_root,
                    moved_root=moved_root,
                    prepared=prepared,
                    plans=plans,
                )
            detail = _create_child(
                conn, planned, parent_id, child, prepared, log_source, cover_path
            )
            records.append(
                {
                    "resource_id": int(detail["id"]),
                    "code": str(detail["code"]),
                    "title": str(detail["title"]),
                }
            )
    except BaseException:
        # `archive_one` 的 move_back 只搬目录，改过的二级文件名得自己还原。
        _undo_renames(renamed)
        raise
    return records


def _plan_child(
    conn: sqlite3.Connection,
    original: Path,
    moved: Path,
    prepared: Prepared,
    child: models.ArchiveChildInput,
) -> PlannedChild:
    """把标题、编号、改名后的路径一次算好再动磁盘（R-017 / D-05）。

    标题必须用**改名前的路径**推：改名后 `default_title` 拿到的是编号而不是「第一集」。
    """
    resolved_type = child_type_id(conn, prepared.type_id, child.type_id)
    code = allocate_code(conn, resolved_type)
    target = models.naming_target(original, moved, code)
    return PlannedChild(
        path=target,
        code=code,
        type_id=resolved_type,
        title=models.require_title(child.title, original),
    )


def _undo_renames(renames: list[tuple[Path, str]]) -> None:
    """逆序改回原名：正序可能撞上后一条条目改名后腾出来的名字。"""
    for current, original_name in reversed(renames):
        files.rename_path(current, original_name)


def _create_child(
    conn: sqlite3.Connection,
    planned: PlannedChild,
    parent_id: int,
    child: models.ArchiveChildInput,
    prepared: Prepared,
    log_source: str,
    cover_path: str | None,
) -> dict[str, Any]:
    return create_resource(
        conn,
        code=planned.code,
        title=planned.title,
        type_id=planned.type_id,
        author_id=prepared.author_id if child.author_id is None else child.author_id,
        correction_id=child.correction_id,
        alias=child.alias,
        date=child.date or prepared.date,
        cover_path=cover_path,
        file_path=str(planned.path),
        remark=child.remark,
        extras=list(child.extras) if child.extras else None,
        parent_id=parent_id,
        log_source=log_source,
    )
