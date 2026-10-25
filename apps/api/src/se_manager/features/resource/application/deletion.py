"""资源删除：级联删二级与扩展值，并同步删除数据目录内的文件（R-020 / 迭代第 1 条）。"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from typing import Any

from se_manager.core.logfmt import block
from se_manager.core.values import optional_text
from se_manager.features.config.application import queries as config_queries
from se_manager.features.config.domain.models import DIR_TYPE_RESOURCE
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.infrastructure import repository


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
    deleted: list[int] = []
    cascaded: list[int] = []
    skipped: list[dict[str, Any]] = []
    files_deleted: list[str] = []
    files_skipped: list[dict[str, Any]] = []
    data_dir = _data_dir(conn) if delete_files else None
    for resource_id in resource_ids:
        row = repository.get_resource(conn, resource_id)
        if row is None:
            skipped.append({"id": resource_id, "reason": "资源不存在"})
            continue
        children = repository.list_children(conn, resource_id)
        child_ids = [int(child["id"]) for child in children]
        files_before = len(files_deleted)
        skipped_before = len(files_skipped)
        if delete_files:
            for item in [row, *children]:
                _remove_data_file(item["file_path"], data_dir, files_deleted, files_skipped)
        repository.delete_extras(conn, [resource_id, *child_ids])
        repository.delete_resources(conn, child_ids)
        repository.delete_resources(conn, [resource_id])
        deleted.append(resource_id)
        cascaded.extend(child_ids)
        details: list[str] = []
        if child_ids:
            details.append(f"二级：{len(child_ids)} 条")
        if delete_files:
            removed = len(files_deleted) - files_before
            missed = len(files_skipped) - skipped_before
            details.append(f"文件：已删除 {removed} 个，跳过 {missed} 个")
        write_log(conn, content=block(f"删除资源：{row['code']} {row['title']}", details))
    return {
        "deleted": deleted,
        "cascaded": cascaded,
        "skipped": skipped,
        "files_deleted": files_deleted,
        "files_skipped": files_skipped,
    }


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
