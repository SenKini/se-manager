"""字典领域模型：三级树深度、内置 id 与字段校验（R-039 / R-040 / I-09）。

种子数据（apps/api/migrations/0002_seed.sql）用固定 id 写入，代码只能依赖这些固定 id；
运行时一律读表，不写死 label / value 文案。
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

# 树的层级：大类 → 字典项 → 二级项（最多三级，R-039）。
DEPTH_ROOT = 1
DEPTH_ITEM = 2
DEPTH_SUB = 3

ROOT_DOWNLOAD_STATUS = 1
ROOT_RESOURCE_TYPE = 2
ROOT_FILE_TYPE = 3
ROOT_CONFIG_TYPE = 4
ROOT_CORRECTION = 5
ROOT_FAVORITE_STATUS = 6

# 种子数据里的大类，顺序即展示顺序（按 id 升序）。
DICT_ROOT_IDS: tuple[int, ...] = (
    ROOT_DOWNLOAD_STATUS,
    ROOT_RESOURCE_TYPE,
    ROOT_FILE_TYPE,
    ROOT_CONFIG_TYPE,
    ROOT_CORRECTION,
    ROOT_FAVORITE_STATUS,
)

# 种子数据带固定 id 的行：不可删除，只能改标签（重启后 INSERT OR IGNORE 会补回）。
BUILTIN_IDS: frozenset[int] = frozenset(
    {
        *DICT_ROOT_IDS,
        101,
        102,
        103,
        201,
        202,
        203,
        204,
        205,
        606,
        301,
        302,
        401,
        402,
        404,
        501,
        502,
        503,
        601,
        602,
        603,
    }
)

_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_]{1,50}$")
_LABEL_LIMIT = 50
_VALUE_LIMIT = 200


class DictValidationError(ValueError):
    """字典字段不合法（映射成 400）。"""


@dataclass(frozen=True, slots=True)
class DictNode:
    """树节点；children 为空列表表示叶子。"""

    id: int
    parent_id: int | None
    key: str | None
    value: str | None
    label: str
    depth: int
    children: tuple[DictNode, ...] = ()

    @property
    def builtin(self) -> bool:
        return self.id in BUILTIN_IDS

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "parent_id": self.parent_id,
            "key": self.key,
            "value": self.value,
            "label": self.label,
            "depth": self.depth,
            "builtin": self.builtin,
            "children": [child.to_dict() for child in self.children],
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any], *, depth: int) -> DictNode:
        parent_id = data.get("parent_id")
        return cls(
            id=int(data["id"]),
            parent_id=None if parent_id is None else int(parent_id),
            key=_optional_text(data.get("key")),
            value=_optional_text(data.get("value")),
            label=str(data.get("label") or ""),
            depth=depth,
        )


def is_builtin(item_id: int) -> bool:
    return item_id in BUILTIN_IDS


def normalize_key(raw: object) -> str | None:
    text = _optional_text(raw)
    if text is None:
        return None
    if not _KEY_PATTERN.match(text):
        raise DictValidationError("key 只能是字母、数字、下划线，长度 1-50")
    return text


def normalize_value(raw: object) -> str | None:
    text = _optional_text(raw)
    if text is None:
        return None
    if len(text) > _VALUE_LIMIT:
        raise DictValidationError(f"value 不能超过 {_VALUE_LIMIT} 个字符")
    return text


def normalize_label(raw: object) -> str:
    text = _optional_text(raw)
    if text is None:
        raise DictValidationError("label 不能为空")
    if len(text) > _LABEL_LIMIT:
        raise DictValidationError(f"label 不能超过 {_LABEL_LIMIT} 个字符")
    return text


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
