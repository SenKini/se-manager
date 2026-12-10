"""资源领域模型。只描述业务形状，不依赖框架与数据库。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from se_manager.core.values import optional_int, optional_text

LEVEL_ROOT = 0
LEVEL_CHILD = 1

# 资源类型树挂在字典大类 2（resource_type）下。
RESOURCE_TYPE_ROOT_ID = 2

FILE_TYPE_FILE = 301
FILE_TYPE_DIRECTORY = 302


class InvalidCodeError(ValueError):
    """编号无法解析成「前缀 + 流水号」。"""


@dataclass(frozen=True, slots=True)
class Resource:
    id: int
    code: str
    title: str
    alias: str | None = None
    cover_path: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    parent_id: int | None = None
    level: int = LEVEL_ROOT
    date: str | None = None
    file_path: str | None = None
    file_type_id: int | None = None
    remark: str | None = None

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> Resource:
        return cls(
            id=int(data["id"]),
            code=str(data["code"]),
            title=str(data["title"]),
            alias=optional_text(data.get("alias")),
            cover_path=optional_text(data.get("cover_path")),
            type_id=optional_int(data.get("type_id")),
            author_id=optional_int(data.get("author_id")),
            correction_id=optional_int(data.get("correction_id")),
            parent_id=optional_int(data.get("parent_id")),
            level=int(data.get("level") or LEVEL_ROOT),
            date=optional_text(data.get("date")),
            file_path=optional_text(data.get("file_path")),
            file_type_id=optional_int(data.get("file_type_id")),
            remark=optional_text(data.get("remark")),
        )
