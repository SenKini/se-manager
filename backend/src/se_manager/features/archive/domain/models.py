"""归档领域模型：扫描条目、清单输入与路径规则（R-001 – R-013）。"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MODE_INCREMENTAL = "incremental"
MODE_REPLACE = "replace"
MODES = frozenset({MODE_INCREMENTAL, MODE_REPLACE})

LEVEL_ROOT = 0
LEVEL_CHILD = 1
MAX_LEVEL = LEVEL_CHILD

MAX_TITLE_LENGTH = 200
MAX_REMARK_LENGTH = 1000
MAX_CHILDREN = 500
MAX_ITEMS = 200


class ArchiveValidationError(ValueError):
    """归档输入不合法，由用例层转成 400。"""


def normalize_child_name(value: object) -> str:
    """二级条目只能是上级目录里的一个名字，不能带路径分隔符或指向上级。"""
    name = "" if value is None else str(value).strip()
    if not name:
        raise ArchiveValidationError("二级条目缺少名称")
    invalid = any(char in '<>:"|?*' for char in name)
    if (
        name in {".", ".."}
        or "/" in name
        or "\\" in name
        or invalid
        or name.endswith(".")
        or any(ord(char) < 32 for char in name)
    ):
        raise ArchiveValidationError(f"二级条目名称不合法: {name}")
    return name


def normalize_mode(value: object) -> str:
    """增量：直接新增；覆盖：先删掉该作者名下的全部一级资源再归档。"""
    text = MODE_INCREMENTAL if value is None else str(value).strip().lower()
    if text not in MODES:
        raise ArchiveValidationError(f"未知归档方式: {value}")
    return text


def normalize_path(value: object) -> Path:
    raw = "" if value is None else str(value).strip().strip('"')
    if not raw:
        raise ArchiveValidationError("路径不能为空")
    path = Path(raw)
    if not path.is_absolute():
        raise ArchiveValidationError(f"路径必须是绝对路径: {raw}")
    return path


def is_within(child: Path, parent: Path) -> bool:
    """child 是否在 parent 之内（不含 parent 自身）。"""
    try:
        child.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return child.resolve() != parent.resolve()


def same_drive(source: Path, target: Path) -> bool:
    return (
        os.path.splitdrive(str(source.resolve()))[0].lower()
        == os.path.splitdrive(str(target.resolve()))[0].lower()
    )


def naming_target(source: Path, target_dir: Path, code: str) -> Path:
    """按编号命名，扩展名保留（R-006）；目录没有扩展名，不能按最后一个点截断。"""
    suffix = "" if source.is_dir() else source.suffix
    return target_dir / f"{code}{suffix}"


def default_title(source: Path) -> str:
    return title_from_name(source.name, source.is_dir())


def title_from_name(name: str, is_dir: bool) -> str:
    """标题默认值：文件去掉扩展名，目录原样保留（目录名里的点不是后缀）。"""
    if is_dir:
        return name
    return Path(name).stem or name


@dataclass(frozen=True, slots=True)
class ScanEntry:
    name: str
    path: str
    is_dir: bool
    size_bytes: int
    modified_at: str
    children: tuple[ScanEntry, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "path": self.path,
            "is_dir": self.is_dir,
            "size_bytes": self.size_bytes,
            "modified_at": self.modified_at,
            "children": [child.to_dict() for child in self.children],
        }

    @property
    def title(self) -> str:
        """一级/二级条目的默认标题，前端直接用它填清单，不再自己截后缀。"""
        return title_from_name(self.name, self.is_dir)


@dataclass(frozen=True, slots=True)
class DirNode:
    """目录树节点：只描述一层子目录，供扫描范围逐层懒加载。"""

    name: str
    path: str
    entry_count: int
    has_subdirs: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "path": self.path,
            "entry_count": self.entry_count,
            "has_subdirs": self.has_subdirs,
        }


@dataclass(frozen=True, slots=True)
class ArchiveChildInput:
    name: str
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    alias: str | None = None
    date: str | None = None
    remark: str | None = None
    cover_path: str | None = None
    extras: tuple[Mapping[str, Any], ...] = ()

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> ArchiveChildInput:
        name = normalize_child_name(data.get("name"))
        return cls(
            name=name,
            title=_clean_text(data.get("title")),
            type_id=_optional_int(data.get("type_id")),
            author_id=_optional_int(data.get("author_id")),
            correction_id=_optional_int(data.get("correction_id")),
            alias=_clean_text(data.get("alias")),
            date=_clean_text(data.get("date")),
            remark=_clean_text(data.get("remark")),
            cover_path=_clean_text(data.get("cover_path")),
            extras=_extras(data.get("extras")),
        )


@dataclass(frozen=True, slots=True)
class ArchiveItemInput:
    path: str | None = None
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    alias: str | None = None
    date: str | None = None
    remark: str | None = None
    cover_path: str | None = None
    extras: tuple[Mapping[str, Any], ...] = ()
    children: tuple[ArchiveChildInput, ...] = field(default_factory=tuple)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> ArchiveItemInput:
        raw_children = data.get("children") or []
        if len(raw_children) > MAX_CHILDREN:
            raise ArchiveValidationError(f"单条归档最多 {MAX_CHILDREN} 个二级条目")
        return cls(
            path=_clean_text(data.get("path")),
            title=_clean_text(data.get("title")),
            type_id=_optional_int(data.get("type_id")),
            author_id=_optional_int(data.get("author_id")),
            correction_id=_optional_int(data.get("correction_id")),
            alias=_clean_text(data.get("alias")),
            date=_clean_text(data.get("date")),
            remark=_clean_text(data.get("remark")),
            cover_path=_clean_text(data.get("cover_path")),
            extras=_extras(data.get("extras")),
            children=tuple(ArchiveChildInput.from_mapping(item) for item in raw_children),
        )


def require_title(value: object, fallback: Path) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        text = default_title(fallback)
    if len(text) > MAX_TITLE_LENGTH:
        raise ArchiveValidationError(f"标题不能超过 {MAX_TITLE_LENGTH} 个字符")
    return text


def _clean_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _extras(value: object) -> tuple[Mapping[str, Any], ...]:
    """归档表单可以顺手填扩展字段：[{field_id, value}, …]。"""
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ArchiveValidationError("扩展字段必须是数组")
    items: list[Mapping[str, Any]] = []
    for entry in value:
        if not isinstance(entry, Mapping):
            raise ArchiveValidationError("扩展字段项必须是对象")
        field_id = _optional_int(entry.get("field_id"))
        if field_id is None:
            raise ArchiveValidationError("扩展字段缺少 field_id")
        items.append({"field_id": field_id, "value": entry.get("value")})
    return tuple(items)


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError as exc:
        raise ArchiveValidationError(f"需要整数值: {value}") from exc
