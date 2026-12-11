"""预检结果的数据形状与「同键多行」的合并规则。

单独成模块是为了让预检的解析逻辑与结果结构分开：`preflight.py` 只负责读表校验，
结果的合并语义留在这里，`importing.py` 也直接消费这两个类型。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from se_manager.features.impexp.domain import models


@dataclass(slots=True)
class ParsedRow:
    number: int
    data: dict[str, Any]
    extras: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class Parsed:
    kind: str
    mode: str
    total: int
    rows: list[ParsedRow]
    errors: list[dict[str, Any]]
    warnings: list[dict[str, Any]] = field(default_factory=list)
    warning_total: int = 0

    def report(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "mode": self.mode,
            "total": self.total,
            "valid": len(self.rows),
            "errors": self.errors,
            "warnings": self.warnings,
            "warning_total": self.warning_total,
        }


def can_merge(kind: str, mode: str) -> bool:
    """覆盖模式下同编号的多行是同一条记录的分批填写，合并成一次更新；增量模式视为错误。"""
    return kind == models.KIND_RESOURCE and mode == models.MODE_OVERWRITE


def duplicate_message(kind: str, key: str) -> str:
    if kind == models.KIND_RESOURCE:
        return f"编号 {key} 重复"
    return f"文件内重复：{key}"


def merge_row(target: ParsedRow, incoming: ParsedRow) -> None:
    """后出现的行覆盖先出现的字段；扩展字段按 field_id 合并，避免分批填写时互相覆盖。"""
    extras = {int(item["field_id"]): item for item in target.extras}
    extras.update({int(item["field_id"]): item for item in incoming.extras})
    target.data.update(incoming.data)
    target.extras = list(extras.values())
