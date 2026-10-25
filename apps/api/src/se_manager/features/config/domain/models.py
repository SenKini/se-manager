"""目录配置领域模型：目录类型、路径规范化与磁盘状态检查（R-031 / R-032）。"""

from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONFIG_TYPE_ROOT_ID = 4

DIR_TYPE_ARCHIVE = 401
DIR_TYPE_RESOURCE = 402
DIR_TYPE_LOG = 403
DIR_TYPE_BACKUP = 404

CONFIG_TYPE_IDS = frozenset({DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE, DIR_TYPE_LOG, DIR_TYPE_BACKUP})

MAX_PATH_LENGTH = 1000


class PathValidationError(ValueError):
    """路径不满足约束（绝对、存在、可写），由用例层转成 400。"""


@dataclass(frozen=True, slots=True)
class Config:
    id: int
    path: str
    type_id: int | None = None
    is_main: bool = False
    type_label: str | None = None

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> Config:
        return cls(
            id=int(data["id"]),
            path=str(data["path"]),
            type_id=_optional_int(data.get("type_id")),
            is_main=bool(data.get("is_main")),
            type_label=_optional_text(data.get("type_label")),
        )


def normalize_path(value: object) -> str:
    raw = "" if value is None else str(value).strip().strip('"')
    if not raw:
        raise PathValidationError("目录路径不能为空")
    if len(raw) > MAX_PATH_LENGTH:
        raise PathValidationError(f"目录路径不能超过 {MAX_PATH_LENGTH} 个字符")
    path = Path(raw)
    if not path.is_absolute() or not path.anchor:
        raise PathValidationError(f"目录路径必须是绝对路径: {raw}")
    return str(path)


def inspect_path(value: object) -> dict[str, Any]:
    """给表单用的三项检查：绝对 / 存在 / 可写，以及不存在时能否创建。"""
    try:
        normalized = normalize_path(value)
    except PathValidationError as error:
        return {
            "path": "" if value is None else str(value),
            "absolute": False,
            "exists": False,
            "writable": False,
            "creatable": False,
            "reason": str(error),
        }
    path = Path(normalized)
    exists = path.is_dir()
    writable = _is_writable(path) if exists else False
    creatable = False if exists else _is_writable(path.parent)
    reason = ""
    if not exists:
        reason = "目录不存在" if path.parent.is_dir() else "上级目录不存在"
    elif not writable:
        reason = "目录不可写"
    return {
        "path": normalized,
        "absolute": True,
        "exists": exists,
        "writable": writable,
        "creatable": creatable,
        "reason": reason,
    }


def ensure_directory(value: object) -> Path:
    """创建缺失的目录（含上级），再复查可写；失败抛 PathValidationError。"""
    normalized = normalize_path(value)
    path = Path(normalized)
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise PathValidationError(f"创建目录失败: {error}") from error
    if not path.is_dir():
        raise PathValidationError(f"路径不是目录: {path}")
    if not _is_writable(path):
        raise PathValidationError(f"目录不可写: {path}")
    return path


def require_usable(value: object) -> str:
    """保存前的硬性校验：必须绝对、存在且可写（R-032）。"""
    normalized = normalize_path(value)
    path = Path(normalized)
    if not path.exists():
        raise PathValidationError(f"目录不存在: {path}")
    if not path.is_dir():
        raise PathValidationError(f"路径不是目录: {path}")
    if not _is_writable(path):
        raise PathValidationError(f"目录不可写: {path}")
    return normalized


def _is_writable(path: Path) -> bool:
    """真正写一个临时文件判断可写性；os.access 在 Windows 上不可靠。"""
    if not path.is_dir():
        return False
    try:
        handle, name = tempfile.mkstemp(prefix=".se-manager-probe-", dir=path)
    except OSError:
        return False
    os.close(handle)
    with contextlib.suppress(OSError):
        os.unlink(name)
    return True


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text if text else None


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    return int(str(value))
