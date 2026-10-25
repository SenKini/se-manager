"""作者领域模型：名称、收藏状态、截至日期与作者类型约束（R-028 / R-029）。"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

FAVORITE_STATUS_COMPLETE = 601
FAVORITE_STATUS_PARTIAL = 602
FAVORITE_STATUS_UNKNOWN = 603
FAVORITE_STATUS_IDS = frozenset(
    {FAVORITE_STATUS_COMPLETE, FAVORITE_STATUS_PARTIAL, FAVORITE_STATUS_UNKNOWN}
)

MAX_NAME_LENGTH = 100
MAX_REMARK_LENGTH = 500
DEADLINE_FORMAT = "%Y-%m-%d"

_DEADLINE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class AuthorValidationError(ValueError):
    """作者字段不满足约束，由用例层转成 400。"""


@dataclass(frozen=True, slots=True)
class Author:
    id: int
    name: str
    favorite_status_id: int | None = None
    deadline: str | None = None
    remark: str | None = None
    type_ids: tuple[int, ...] = ()

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> Author:
        return cls(
            id=int(data["id"]),
            name=str(data["name"]),
            favorite_status_id=_optional_int(data.get("favorite_status_id")),
            deadline=_optional_text(data.get("deadline")),
            remark=_optional_text(data.get("remark")),
            type_ids=_type_ids(data.get("type_ids")),
        )


def _type_ids(value: object) -> tuple[int, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(int(item) for item in value if isinstance(item, int))


def normalize_name(value: object) -> str:
    name = "" if value is None else str(value).strip()
    if not name:
        raise AuthorValidationError("作者名称不能为空")
    if len(name) > MAX_NAME_LENGTH:
        raise AuthorValidationError(f"作者名称不能超过 {MAX_NAME_LENGTH} 个字符")
    return name


def normalize_remark(value: object) -> str | None:
    if value is None:
        return None
    remark = str(value).strip()
    if not remark:
        return None
    if len(remark) > MAX_REMARK_LENGTH:
        raise AuthorValidationError(f"备注不能超过 {MAX_REMARK_LENGTH} 个字符")
    return remark


def normalize_deadline(value: object) -> str | None:
    """截至日期只做展示，不提醒（R-028）；格式必须是 YYYY-MM-DD。"""
    if value is None:
        return None
    deadline = str(value).strip()
    if not deadline:
        return None
    if not _DEADLINE_PATTERN.match(deadline):
        raise AuthorValidationError("截至日期格式必须是 YYYY-MM-DD")
    try:
        datetime.strptime(deadline, DEADLINE_FORMAT)
    except ValueError as error:
        raise AuthorValidationError(f"截至日期不是有效日期: {deadline}") from error
    return deadline


def normalize_favorite_status(value: object) -> int | None:
    status = _optional_int(value)
    if status is not None and status not in FAVORITE_STATUS_IDS:
        raise AuthorValidationError("收藏状态必须是 601（完全收藏）、602（部分收藏）或 603（未知）")
    return status


def normalize_type_ids(values: Iterable[object]) -> list[int]:
    """作者类型去重并保持提交顺序；类型是否合法由用例层对照字典校验。"""
    result: list[int] = []
    for value in values:
        if value is None or value == "":
            continue
        type_id = int(str(value))
        if type_id not in result:
            result.append(type_id)
    return result


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text if text else None


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    return int(str(value))
