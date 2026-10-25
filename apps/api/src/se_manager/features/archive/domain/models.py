"""归档领域模型：来源、扫描条目、清单输入与路径规则（R-001 – R-013）。"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SOURCE_DOWNLOAD = "download"
SOURCE_SCAN = "scan"
SOURCES = frozenset({SOURCE_DOWNLOAD, SOURCE_SCAN})

LEVEL_ROOT = 0
LEVEL_CHILD = 1
MAX_LEVEL = LEVEL_CHILD

MAX_TITLE_LENGTH = 200
MAX_REMARK_LENGTH = 1000
MAX_CHILDREN = 500


class ArchiveValidationError(ValueError):
    """归档输入不合法，由用例层转成 400。"""


def normalize_source(value: object) -> str:
    text = "" if value is None else str(value).strip().lower()
    if text not in SOURCES:
        raise ArchiveValidationError(f"未知归档来源: {value}")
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
    """按编号命名，扩展名保留（R-006）。"""
    return target_dir / f"{code}{source.suffix}"


def default_title(source: Path) -> str:
    return source.name if source.is_dir() else source.stem or source.name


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
            "path": self.path,
            "is_dir": self.is_dir,
            "size_bytes": self.size_bytes,
            "modified_at": self.modified_at,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass(frozen=True, slots=True)
class ArchiveChildInput:
    name: str
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    date: str | None = None
    remark: str | None = None

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> ArchiveChildInput:
        name = _clean_text(data.get("name"))
        if not name:
            raise ArchiveValidationError("二级条目缺少名称")
        return cls(
            name=name,
            title=_clean_text(data.get("title")),
            type_id=_optional_int(data.get("type_id")),
            author_id=_optional_int(data.get("author_id")),
            date=_clean_text(data.get("date")),
            remark=_clean_text(data.get("remark")),
        )


@dataclass(frozen=True, slots=True)
class ArchiveItemInput:
    download_id: int | None = None
    path: str | None = None
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    date: str | None = None
    remark: str | None = None
    children: tuple[ArchiveChildInput, ...] = field(default_factory=tuple)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> ArchiveItemInput:
        raw_children = data.get("children") or []
        if len(raw_children) > MAX_CHILDREN:
            raise ArchiveValidationError(f"单条归档最多 {MAX_CHILDREN} 个二级条目")
        return cls(
            download_id=_optional_int(data.get("download_id")),
            path=_clean_text(data.get("path")),
            title=_clean_text(data.get("title")),
            type_id=_optional_int(data.get("type_id")),
            author_id=_optional_int(data.get("author_id")),
            correction_id=_optional_int(data.get("correction_id")),
            date=_clean_text(data.get("date")),
            remark=_clean_text(data.get("remark")),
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


def _optional_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value))
    except ValueError as exc:
        raise ArchiveValidationError(f"需要整数值: {value}") from exc
