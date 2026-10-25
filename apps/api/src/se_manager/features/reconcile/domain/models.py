"""对账领域模型：五类差异、检查范围与只读约束（R-035 – R-038）。

对账只读：本模块只定义数据结构，不持有连接，也不提供任何修复动作。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# 目录类型（config.type_id）：对账只支持归档目录与资源主目录（A-4 / Q-4）。
DIR_TYPE_ARCHIVE = 401
DIR_TYPE_RESOURCE = 402
SUPPORTED_DIR_TYPES = (DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE)

KIND_FILE_MISSING = "file_missing"
KIND_UNREGISTERED = "unregistered_file"
KIND_DUPLICATE_CODE = "duplicate_code"
KIND_SEQUENCE = "sequence_anomaly"
KIND_ORPHAN_EXTRA = "orphan_extra"
KIND_ALL = "all"

KINDS: tuple[str, ...] = (
    KIND_FILE_MISSING,
    KIND_UNREGISTERED,
    KIND_DUPLICATE_CODE,
    KIND_SEQUENCE,
    KIND_ORPHAN_EXTRA,
)

KIND_LABELS: dict[str, str] = {
    KIND_FILE_MISSING: "文件缺失",
    KIND_UNREGISTERED: "未登记文件",
    KIND_DUPLICATE_CODE: "重复编号",
    KIND_SEQUENCE: "流水号异常",
    KIND_ORPHAN_EXTRA: "孤儿扩展值",
    KIND_ALL: "全部差异",
}

STATUS_RUNNING = "running"
STATUS_DONE = "done"
STATUS_CANCELLED = "cancelled"
STATUS_FAILED = "failed"
TERMINAL_STATUSES = (STATUS_DONE, STATUS_CANCELLED, STATUS_FAILED)


class ReconcileValidationError(ValueError):
    """参数不合法（目录类型、资源类型、导出分类等）。"""


@dataclass(slots=True)
class DiffItem:
    """一条差异；字段与设计 20 的表格列一一对应。"""

    kind: str
    reason: str
    code: str | None = None
    title: str | None = None
    path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "code": self.code,
            "title": self.title,
            "path": self.path,
            "reason": self.reason,
        }


@dataclass(slots=True)
class Scope:
    """检查范围：目录类型必选，资源类型为空表示全部类型。"""

    dir_type_id: int
    type_ids: tuple[int, ...] = ()

    @property
    def all_types(self) -> bool:
        return not self.type_ids

    def to_dict(self) -> dict[str, Any]:
        return {
            "dir_type_id": self.dir_type_id,
            "type_ids": list(self.type_ids),
            "all_types": self.all_types,
        }

    @classmethod
    def normalize(cls, dir_type_id: object, type_ids: object) -> Scope:
        if not isinstance(dir_type_id, int) or isinstance(dir_type_id, bool):
            raise ReconcileValidationError("对账只支持归档目录与资源目录两种范围")
        if dir_type_id not in SUPPORTED_DIR_TYPES:
            raise ReconcileValidationError("对账只支持归档目录与资源目录两种范围")
        if not isinstance(type_ids, (list, tuple)):
            raise ReconcileValidationError("资源类型必须是整数列表")
        cleaned: list[int] = []
        for value in type_ids:
            if not isinstance(value, int) or isinstance(value, bool):
                raise ReconcileValidationError("资源类型必须是整数列表")
            if value not in cleaned:
                cleaned.append(value)
        if len(cleaned) > 200:
            raise ReconcileValidationError("资源类型不能超过 200 项")
        return cls(dir_type_id=dir_type_id, type_ids=tuple(cleaned))


def normalize_kind(raw: object) -> str:
    kind = str(raw or "")
    if kind not in KINDS:
        raise ReconcileValidationError(f"未知的差异分类: {kind}")
    return kind


def normalize_kind_filter(raw: object) -> str:
    """列表与导出允许 all，用于设计 20 的「全部」分类。"""
    kind = str(raw or "")
    if kind == KIND_ALL:
        return KIND_ALL
    return normalize_kind(kind)
