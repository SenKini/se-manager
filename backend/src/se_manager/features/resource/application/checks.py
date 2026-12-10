"""资源校验的只读规则：只返回中文原因，不抛异常、不写库（I-02 / R-005 / R-006）。"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from se_manager.features.resource.domain.models import FILE_TYPE_FILE, RESOURCE_TYPE_ROOT_ID
from se_manager.features.resource.infrastructure import references, repository

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True, slots=True)
class Draft:
    """一行待写入资源的可校验字段；None 表示未填，不是错误。"""

    title: Any = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    date: Any = None
    file_path: Any = None


def title_issue(title: Any) -> str | None:
    return None if _text(title) else "标题不能为空"


def type_issue(conn: sqlite3.Connection, type_id: int | None, *, root: bool) -> str | None:
    """类型存在性；root=True 时还要求是一级资源类型（201–205），不能直接用 606。"""
    if type_id is None:
        return None
    if not repository.type_belongs_to_resources(conn, type_id):
        return f"资源类型不存在: {type_id}"
    if root and repository.type_parent_id(conn, type_id) != RESOURCE_TYPE_ROOT_ID:
        return f"一级资源只能使用一级资源类型: {type_id}"
    return None


def reference_issues(conn: sqlite3.Connection, author_id: Any, correction_id: Any) -> list[str]:
    issues: list[str] = []
    if author_id is not None and not references.author_exists(conn, int(str(author_id))):
        issues.append(f"作者不存在: {author_id}")
    if correction_id is not None and not references.type_exists(conn, int(str(correction_id))):
        issues.append(f"修正情况不存在: {correction_id}")
    return issues


def date_issue(value: Any) -> str | None:
    text = _text(value)
    if text is None or _is_date(text):
        return None
    return f"日期不是 YYYY-MM-DD：{text}"


def path_issue(file_path: Any) -> str | None:
    """R-005：填了文件路径就必须真实存在，否则落库后无法归档也无法对账。"""
    text = _text(file_path)
    if text is None or Path(text).exists():
        return None
    return f"文件路径不存在：{text}"


def issues(conn: sqlite3.Connection, draft: Draft, *, root: bool = True) -> list[str]:
    """按固定顺序 标题 → 类型 → 引用 → 日期 → 路径 给出原因，每类只取首条。"""
    found = [
        title_issue(draft.title),
        type_issue(conn, draft.type_id, root=root),
        *reference_issues(conn, draft.author_id, draft.correction_id),
        date_issue(draft.date),
        path_issue(draft.file_path),
    ]
    return [item for item in found if item is not None]


def child_issues(
    conn: sqlite3.Connection,
    parent_type_id: Any,
    child_type_id: int | None,
    *,
    parent_level: int = 0,
    parent_path: Any = None,
    child_path: Any = None,
    parent_file_type: Any = None,
) -> list[str]:
    """二级资源的四条规则：父级不能是文件、最多两级、类型不越级、落在父目录内（R-004 / R-014 / R-016）。"""
    issues: list[str] = []
    if _is_file_type(parent_file_type):
        issues.append("单文件资源不能包含二级资源")
    if parent_level >= 1:
        issues.append("最多两级，二级资源下不能再挂子级")
    type_problem = child_type_issue(conn, parent_type_id, child_type_id)
    if type_problem is not None:
        issues.append(type_problem)
    inside_problem = inside_issue(parent_path, child_path)
    if inside_problem is not None:
        issues.append(inside_problem)
    return issues


def inside_issue(parent_path: Any, child_path: Any) -> str | None:
    """二级资源必须落在父资源目录内；两端任一为空时不校验（R-004）。"""
    if _inside(child_path, parent_path):
        return None
    return f"二级资源必须位于一级资源目录内: {_text(child_path)}"


def _is_file_type(file_type: Any) -> bool:
    """父级本身是单个文件时不允许挂二级（R-014）。"""
    try:
        return file_type is not None and int(str(file_type)) == FILE_TYPE_FILE
    except ValueError:
        return False


def child_type_issue(
    conn: sqlite3.Connection, parent_type_id: Any, child_type_id: int | None
) -> str | None:
    """二级资源只能沿用上级类型，或选上级类型下的三级类型（如 203 动画 → 606 剧集）。"""
    if child_type_id is None or parent_type_id is None:
        return None
    parent_id = int(str(parent_type_id))
    if child_type_id == parent_id or repository.type_parent_id(conn, child_type_id) == parent_id:
        return None
    return "二级资源的类型必须是上级类型或其下的二级类型"


def _inside(child: Any, parent: Any) -> bool:
    child_text = _text(child)
    parent_text = _text(parent)
    if child_text is None or parent_text is None:
        return True
    try:
        Path(child_text).resolve().relative_to(Path(parent_text).resolve())
    except ValueError:
        return False
    return True


def _is_date(text: str) -> bool:
    if not DATE_PATTERN.match(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
