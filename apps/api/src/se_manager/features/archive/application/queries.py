"""归档读用例：预检、来源清单、扫描范围与编号预览（R-001 – R-006）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files
from se_manager.features.config.application import queries as config_queries
from se_manager.features.config.application.errors import MainDirMissingError
from se_manager.features.config.domain.models import DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE
from se_manager.features.download.application import queries as download_queries
from se_manager.features.resource.application import queries as resource_queries
from se_manager.features.resource.application.codes import peek_code, prefix_for_type
from se_manager.features.resource.application.type_choices import child_type_id


def preflight(conn: sqlite3.Connection) -> dict[str, Any]:
    """入口页需要的两侧主目录与可归档数量；缺任一侧或目录不可用只给原因，不抛错。"""
    archive = _main_dir(conn, DIR_TYPE_ARCHIVE)
    data = _main_dir(conn, DIR_TYPE_RESOURCE)
    archivable = download_queries.list_archivable(conn)
    blocked: str | None = None
    subdirs = 0
    if archive is None:
        blocked = "还没有设置归档目录主目录，请先到目录配置里指定"
    elif not Path(str(archive["path"])).is_dir():
        blocked = f"归档主目录不存在或不是目录：{archive['path']}，请到目录配置里检查"
    elif data is None:
        blocked = "还没有设置数据目录主目录，无法归档"
    elif not Path(str(data["path"])).is_dir():
        blocked = f"数据目录主目录不存在或不是目录：{data['path']}，请到目录配置里检查"
    else:
        try:
            subdirs = len(files.scan_directory(Path(str(archive["path"]))))
        except (files.MoveError, OSError):
            blocked = f"归档主目录无法读取：{archive['path']}，请检查磁盘或权限"
    return {
        "archive_dir": archive,
        "data_dir": data,
        "archivable_downloads": archivable["total"],
        "archive_subdirs": subdirs,
        "blocked_reason": blocked,
    }


def list_downloads(conn: sqlite3.Connection) -> dict[str, Any]:
    listed = download_queries.list_archivable(conn)
    return {**listed, "items": [_with_children(item) for item in listed["items"]]}


def _with_children(row: Mapping[str, Any]) -> dict[str, Any]:
    """「已下载路径」是目录时把直接条目带出来，供勾选为二级（R-015 / R-036）。

    只扫一层，且读取失败（权限/占用/刚被删）只让这条没有二级可选，不影响整份清单。
    """
    item = dict(row)
    path = Path(str(item.get("path") or ""))
    item["is_dir"] = path.is_dir()
    item["children"] = []
    if item["is_dir"]:
        try:
            item["children"] = [entry.to_dict() for entry in files.list_entries(path)]
        except (files.MoveError, OSError):
            item["children"] = []
    return item


def list_subdirs(conn: sqlite3.Connection, raw_path: object = None) -> dict[str, Any]:
    """列一个目录的直接子目录；不传 path 时列归档主目录，传了则逐层下钻（R-075）。"""
    archive = _require_main_dir(conn, DIR_TYPE_ARCHIVE)
    root = Path(str(archive["path"]))
    if not root.is_dir():
        raise ArchiveInvalidError(f"归档主目录不存在: {root}")
    scope = root if raw_path in (None, "") else models.normalize_path(raw_path)
    if scope.resolve() != root.resolve() and not models.is_within(scope, root):
        raise ArchiveInvalidError(f"目录必须在归档主目录内: {scope}")
    if not scope.is_dir():
        raise ArchiveInvalidError(f"目录不存在: {scope}")
    return {
        "root": str(root),
        "path": str(scope),
        "items": [node.to_dict() for node in files.list_dir_nodes(scope)],
    }


def scan_scope(conn: sqlite3.Connection, raw_path: object) -> dict[str, Any]:
    archive = _require_main_dir(conn, DIR_TYPE_ARCHIVE)
    root = Path(str(archive["path"]))
    scope = models.normalize_path(raw_path)
    if not models.is_within(scope, root):
        raise ArchiveInvalidError(f"扫描范围必须是归档主目录下的子目录: {scope}")
    if not scope.is_dir():
        raise ArchiveInvalidError(f"扫描范围不存在: {scope}")
    entries = files.scan_directory(scope)
    return {
        "root": str(root),
        "scope": str(scope),
        "items": [entry.to_dict() for entry in entries],
        "total": len(entries),
    }


def preview_codes(
    conn: sqlite3.Connection,
    type_ids: list[int | None] | None = None,
    items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """只读预览下一批编号，不占用流水号（设计 09）。

    传入 items 时按「一级 → 其全部二级」的真实分配顺序预览，二级用自己的类型前缀
    （未指定类型时取上级类型下的二级类型），这样编号既连续又与归档结果一致。
    """
    counters: dict[str, int] = {}
    if items is None:
        wanted = [_ensure_preview_type(conn, type_id) for type_id in type_ids or []]
        return {"codes": [_take(conn, type_id, counters) for type_id in wanted]}
    codes: list[str | None] = []
    child_codes: list[list[str | None]] = []
    for item in items:
        parent_type = _ensure_preview_type(conn, item.get("type_id"))
        codes.append(_take(conn, parent_type, counters))
        child_codes.append(
            [
                _take(conn, _ensure_preview_child_type(conn, parent_type, child), counters)
                for child in item.get("children") or []
            ]
        )
    return {"codes": codes, "children": child_codes}


def _ensure_preview_type(conn: sqlite3.Connection, type_id: object) -> int | None:
    """编号预览的类型必须真实存在，且一级条目只能是一级资源类型（不再静默回退 OTHER）。"""
    if type_id is None:
        return None
    resolved = int(str(type_id))
    if not resource_queries.is_resource_type(conn, resolved):
        raise ArchiveInvalidError(f"资源类型不存在: {type_id}")
    if not resource_queries.is_root_resource_type(conn, resolved):
        raise ArchiveInvalidError(f"一级条目只能使用一级资源类型: {type_id}")
    return resolved


def _ensure_preview_child_type(
    conn: sqlite3.Connection, parent_type_id: int | None, requested: object
) -> int | None:
    """二级条目沿用下级类型规则，指定了不存在的类型时报错。"""
    resolved = None if requested is None else int(str(requested))
    actual = child_type_id(conn, parent_type_id, resolved)
    if actual is not None and not resource_queries.is_resource_type(conn, actual):
        raise ArchiveInvalidError(f"资源类型不存在: {requested}")
    return actual


def _take(conn: sqlite3.Connection, type_id: int | None, counters: dict[str, int]) -> str:
    prefix = prefix_for_type(conn, type_id)
    offset = counters.get(prefix, 0)
    counters[prefix] = offset + 1
    return peek_code(conn, type_id, offset=offset)


def _main_dir(conn: sqlite3.Connection, type_id: int) -> dict[str, Any] | None:
    try:
        return config_queries.main_dir(conn, type_id)
    except MainDirMissingError:
        return None


def _require_main_dir(conn: sqlite3.Connection, type_id: int) -> dict[str, Any]:
    directory = _main_dir(conn, type_id)
    if directory is None:
        raise ArchiveInvalidError("还没有设置归档目录主目录，请先到目录配置里指定")
    return directory
