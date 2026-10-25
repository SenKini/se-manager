"""备份用例：VACUUM INTO 快照数据库，并列出已有备份（迭代计划第 3 条）。"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from se_manager.core.db import Database
from se_manager.core.logfmt import entry, field
from se_manager.features.backup.application.errors import BackupFailedError
from se_manager.features.config.application import queries as config_queries
from se_manager.features.log.application.writer import write_log

BACKUP_PREFIX = "se-manager"
BACKUP_SUFFIX = ".db"


def create_backup(database: Database) -> dict[str, Any]:
    """VACUUM INTO 生成一致性快照；备份目录优先「备份」主目录，否则数据目录下 backups。"""
    with database.session() as conn:
        target_dir = config_queries.backup_dir(conn, database.path.parent)
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            target = _next_path(target_dir)
            conn.execute("VACUUM INTO ?", (str(target),))
        except (OSError, sqlite3.Error) as error:
            raise BackupFailedError(f"备份失败：{error}") from error
    detail = describe(target)
    with database.transaction() as conn:
        write_log(
            conn,
            content=entry(
                f"备份数据库：{detail['name']}",
                after=[field("路径", detail["path"]), field("大小", detail["size_label"])],
            ),
        )
    return detail


def list_backups(database: Database) -> dict[str, Any]:
    with database.session() as conn:
        target_dir = config_queries.backup_dir(conn, database.path.parent)
    items = [describe(path) for path in _backup_files(target_dir)]
    items.sort(key=lambda item: str(item["created_at"]), reverse=True)
    return {"items": items, "total": len(items), "dir": str(target_dir)}


def describe(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "name": path.name,
        "path": str(path),
        "size_bytes": stat.st_size,
        "size_label": _size_label(stat.st_size),
        "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
    }


def _backup_files(target_dir: Path) -> list[Path]:
    if not target_dir.is_dir():
        return []
    return sorted(
        (path for path in target_dir.glob(f"{BACKUP_PREFIX}_*{BACKUP_SUFFIX}") if path.is_file()),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )


def _next_path(target_dir: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = target_dir / f"{BACKUP_PREFIX}_{stamp}{BACKUP_SUFFIX}"
    index = 1
    while candidate.exists():
        candidate = target_dir / f"{BACKUP_PREFIX}_{stamp}_{index}{BACKUP_SUFFIX}"
        index += 1
    return candidate


def _size_label(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / 1024 / 1024:.1f} MB"
