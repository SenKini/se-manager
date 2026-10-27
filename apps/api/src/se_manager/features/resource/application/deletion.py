"""资源删除：级联删二级与扩展值，并同步删除数据目录内的文件（R-020 / 迭代第 1 条）。"""

from __future__ import annotations

import shutil
import sqlite3
from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path
from typing import Any

from se_manager.core.logfmt import entry, field
from se_manager.core.values import optional_text
from se_manager.features.config.application import queries as config_queries
from se_manager.features.config.domain.models import DIR_TYPE_RESOURCE
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.infrastructure import repository


@dataclass(slots=True)
class _Progress:
    deleted: list[int] = dc_field(default_factory=list)
    cascaded: list[int] = dc_field(default_factory=list)
    skipped: list[dict[str, Any]] = dc_field(default_factory=list)
    files_deleted: list[str] = dc_field(default_factory=list)
    files_skipped: list[dict[str, Any]] = dc_field(default_factory=list)


def delete_resources(
    conn: sqlite3.Connection,
    resource_ids: list[int],
    *,
    delete_files: bool = True,
) -> dict[str, Any]:
    """删除资源：级联删二级与扩展值（R-020），并同步删掉数据目录内的文件。

    delete_files=False 供导入覆盖使用：导入不搬动磁盘文件，覆盖删库时也不能删文件。
    只删落在「数据目录」主目录内的 file_path；目录外与不存在的路径记入 files_skipped。
    """
    progress = _Progress()
    data_dir = _data_dir(conn) if delete_files else None
    for resource_id in resource_ids:
        _delete_one(
            conn, resource_id, delete_files=delete_files, data_dir=data_dir, progress=progress
        )
    return {
        "deleted": progress.deleted,
        "cascaded": progress.cascaded,
        "skipped": progress.skipped,
        "files_deleted": progress.files_deleted,
        "files_skipped": progress.files_skipped,
    }


def collect_paths(conn: sqlite3.Connection, resource_ids: list[int]) -> list[Path]:
    """一级资源与它二级资源的磁盘路径：去重，只保留落在数据目录内的。"""
    data_dir = _data_dir(conn)
    found: dict[str, Path] = {}
    for resource_id in resource_ids:
        row = repository.get_resource(conn, resource_id)
        if row is None:
            continue
        for item in [row, *repository.list_children(conn, resource_id)]:
            text = optional_text(item["file_path"])
            if text is None:
                continue
            path = Path(text)
            if data_dir is None or not _within(path, data_dir):
                continue
            found.setdefault(str(path), path)
    return list(found.values())


def preview(conn: sqlite3.Connection, resource_ids: list[int]) -> dict[str, int]:
    """只读预览：将要删除的一级 / 二级条数与文件数（覆盖归档与删作者确认共用）。"""
    roots = 0
    children = 0
    for resource_id in resource_ids:
        if repository.get_resource(conn, resource_id) is None:
            continue
        roots += 1
        children += len(repository.list_children(conn, resource_id))
    return {
        "resources": roots,
        "children": children,
        "files": len(collect_paths(conn, resource_ids)),
    }


def _delete_one(
    conn: sqlite3.Connection,
    resource_id: int,
    *,
    delete_files: bool,
    data_dir: Path | None,
    progress: _Progress,
) -> None:
    row = repository.get_resource(conn, resource_id)
    if row is None:
        progress.skipped.append({"id": resource_id, "reason": "资源不存在"})
        return
    children = repository.list_children(conn, resource_id)
    child_ids = [int(child["id"]) for child in children]
    files_before = len(progress.files_deleted)
    skipped_before = len(progress.files_skipped)
    if delete_files:
        for item in [row, *children]:
            _remove_data_file(
                item["file_path"], data_dir, progress.files_deleted, progress.files_skipped
            )
    repository.delete_extras(conn, [resource_id, *child_ids])
    repository.delete_resources(conn, child_ids)
    repository.delete_resources(conn, [resource_id])
    progress.deleted.append(resource_id)
    progress.cascaded.extend(child_ids)
    details = _detail_rows(
        children,
        delete_files=delete_files,
        removed=progress.files_deleted[files_before:],
        missed=progress.files_skipped[skipped_before:],
    )
    write_log(
        conn,
        content=entry(f"删除资源：{row['code']} {row['title']}", before=details),
    )


def _detail_rows(
    children: list[Any],
    *,
    delete_files: bool,
    removed: list[str],
    missed: list[dict[str, Any]],
) -> list[str]:
    details: list[str] = []
    if children:
        codes = "、".join(str(child["code"]) for child in children)
        details.append(field("二级资源", f"{len(children)} 条"))
        details.append(field("二级编号", codes))
    if delete_files:
        details.extend(field("已删除文件", path) for path in removed)
        details.extend(field("跳过文件", f"{item['path']}（{item['reason']}）") for item in missed)
    return details


def _data_dir(conn: sqlite3.Connection) -> Path | None:
    try:
        directory = config_queries.main_dir(conn, DIR_TYPE_RESOURCE)
    except Exception:
        return None
    return Path(str(directory["path"]))


def _remove_data_file(
    raw_path: object,
    data_dir: Path | None,
    deleted: list[str],
    skipped: list[dict[str, Any]],
) -> None:
    text = optional_text(raw_path)
    if text is None:
        return
    path = Path(text)
    if data_dir is None:
        skipped.append({"path": str(path), "reason": "还没有设置数据目录主目录，文件未删除"})
        return
    if not _within(path, data_dir):
        skipped.append({"path": str(path), "reason": "不在数据目录内，文件未删除"})
        return
    if not path.exists():
        skipped.append({"path": str(path), "reason": "文件已不存在"})
        return
    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError as error:
        skipped.append({"path": str(path), "reason": f"删除失败：{error}"})
        return
    deleted.append(str(path))


def _within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True
