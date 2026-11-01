"""新增资源时把选定的文件移动到数据目录（资源新增的搬运逻辑）。"""

from __future__ import annotations

import shutil
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from se_manager.features.config.application import queries as config_queries
from se_manager.features.config.domain.models import DIR_TYPE_RESOURCE
from se_manager.features.resource.application.errors import ValidationError


def data_dir(conn: sqlite3.Connection) -> Path:
    """资源主目录（402）：新增资源搬文件与打开资源都用它解析路径。"""
    row = config_queries.main_dir(conn, DIR_TYPE_RESOURCE)
    return Path(str(row["path"]))


def resolve_path(conn: sqlite3.Connection, raw: str) -> Path:
    """库里的相对路径按资源主目录解析，绝对路径原样返回。"""
    path = Path(raw).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (data_dir(conn) / path).resolve()


def place_new_file(
    conn: sqlite3.Connection,
    source: str | None,
    code: str,
    parent: Mapping[str, Any] | None,
) -> str | None:
    """把新增资源选定的文件搬进数据目录并返回新路径；没有路径则原样返回 None。"""
    if source is None:
        return None
    origin = Path(source).expanduser()
    root = _configured_root(conn)
    if root is None or _within(origin, root):
        # 没配资源主目录、或文件已经在数据目录里，就不搬
        return str(origin)
    if not origin.is_absolute():
        raise ValidationError(f"文件路径必须是绝对路径: {source}")
    if not origin.exists():
        raise ValidationError(f"文件不存在: {source}")
    target_dir = _target_dir(conn, parent, root)
    if not target_dir.is_dir():
        raise ValidationError(f"目标目录不存在: {target_dir}")
    destination = _destination(origin, target_dir, code, inside_parent=parent is not None)
    if destination.exists():
        raise ValidationError(f"目标位置已存在同名条目: {destination}")
    try:
        shutil.move(str(origin), str(destination))
    except OSError as exc:
        raise ValidationError(f"移动文件失败: {exc}") from exc
    return str(destination)


def restore(moved: Path, origin: Path) -> None:
    """写库失败时把搬走的文件放回原处。"""
    if origin.exists() or not moved.exists():
        return
    try:
        origin.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(moved), str(origin))
    except OSError:
        pass


def _configured_root(conn: sqlite3.Connection) -> Path | None:
    try:
        return data_dir(conn)
    except Exception:  # 主目录没配置/已失效：按原路径保存，前端会提示去目录配置里补
        return None


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _target_dir(conn: sqlite3.Connection, parent: Mapping[str, Any] | None, root: Path) -> Path:
    if parent is None:
        return root
    raw = parent["file_path"]
    if not raw:
        raise ValidationError("上级资源还没有文件路径，无法确定二级资源放哪里")
    path = Path(str(raw))
    if not path.is_absolute():
        path = root / path
    return path


def _destination(origin: Path, target_dir: Path, code: str, *, inside_parent: bool) -> Path:
    if inside_parent:
        return target_dir / origin.name
    suffix = "" if origin.is_dir() else origin.suffix
    return target_dir / f"{code}{suffix}"
