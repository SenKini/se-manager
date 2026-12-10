"""目录配置查询用例：分页列表、统计与主目录读取（R-031 / R-033）。"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from se_manager.features.config.application.errors import (
    ConfigNotFoundError,
    MainDirMissingError,
)
from se_manager.features.config.domain.models import DIR_TYPE_BACKUP
from se_manager.features.config.infrastructure import repository


def list_page(
    conn: sqlite3.Connection,
    *,
    keyword: str | None = None,
    type_id: int | None = None,
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    rows, total = repository.list_configs(
        conn, keyword=keyword, type_id=type_id, page=page, size=size
    )
    items = [
        {
            **dict(row),
            "is_main": bool(row["is_main"]),
        }
        for row in rows
    ]
    return {"items": items, "total": total, "page": page, "size": size}


def get_detail(conn: sqlite3.Connection, config_id: int) -> dict[str, Any]:
    row = repository.get_config(conn, config_id)
    if row is None:
        raise ConfigNotFoundError(f"目录配置不存在: {config_id}")
    return {**dict(row), "is_main": bool(row["is_main"])}


def stats(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        {
            "type_id": row["type_id"],
            "type_label": row["type_label"],
            "total": int(row["total"]),
            "main_total": int(row["main_total"] or 0),
        }
        for row in repository.stats(conn)
    ]


def main_dir(conn: sqlite3.Connection, type_id: int) -> dict[str, Any]:
    """归档/对账统一从这里取主目录，禁止调用方自己猜路径（R-033）。"""
    row = repository.get_main_config(conn, type_id)
    if row is None:
        label = _type_label(conn, type_id)
        raise MainDirMissingError(f"目录类型「{label}」还没有设置主目录，请先到目录配置里指定")
    return {**dict(row), "is_main": True, "path_obj": str(Path(str(row["path"])))}


def backup_dir(conn: sqlite3.Connection, fallback: Path) -> Path:
    """备份目录：优先「备份」主目录（类型 404），否则用 fallback/backups。"""
    row = repository.get_main_config(conn, DIR_TYPE_BACKUP)
    if row is not None and str(row["path"]).strip():
        return Path(str(row["path"]))
    return Path(fallback) / "backups"


def _type_label(conn: sqlite3.Connection, type_id: int) -> str:
    row = conn.execute("SELECT label FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    return str(row["label"]) if row is not None else str(type_id)
