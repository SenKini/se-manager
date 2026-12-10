"""用系统默认程序打开资源文件（资源列表的「打开」操作）。"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

from se_manager.features.resource.application import placement, queries
from se_manager.features.resource.application.errors import ValidationError


def open_resource(conn: sqlite3.Connection, resource_id: int) -> dict[str, Any]:
    detail = queries.get_detail(conn, resource_id)
    raw = detail.get("file_path")
    if not raw:
        raise ValidationError("该资源还没有文件路径")
    path = _existing_path(conn, str(raw))
    if sys.platform != "win32":
        raise ValidationError("当前系统不支持用默认程序打开")
    try:
        # 目录必须用 explore 动词，默认动词双击目录会被资源管理器拒绝（WinError 5）
        if path.is_dir():
            os.startfile(str(path), "explore")
        else:
            os.startfile(str(path))
    except OSError as exc:
        raise ValidationError(f"打开失败: {exc}") from exc
    return {"opened": str(path)}


def _existing_path(conn: sqlite3.Connection, raw: str) -> Path:
    path = placement.resolve_path(conn, raw)
    if not path.exists():
        raise ValidationError(f"文件不存在: {path}")
    return path
