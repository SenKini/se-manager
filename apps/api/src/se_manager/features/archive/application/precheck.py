"""归档前只读预检：逐条给出「源缺失 / 目标不可写 / 编号失败」，不写库也不搬文件（R-004）。

执行路径复用这里的 `resolve`，保证「预检通过」与「写进去」用的是同一套判定，
不出现预检放行、归档到一半才报错的情况（I-02 / I-03）。
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from se_manager.core.values import optional_text
from se_manager.features.archive.application import labels, queries
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import files, repository
from se_manager.features.download.domain.models import STATUS_ARCHIVED, STATUS_DOWNLOADED
from se_manager.features.resource.application import validation
from se_manager.features.resource.application.deletion import preview as deletion_preview
from se_manager.features.resource.application.errors import ValidationError
from se_manager.features.resource.application.type_choices import child_type_id

_ERRORS = (ArchiveInvalidError, models.ArchiveValidationError, ValidationError, files.MoveError)


@dataclass(frozen=True, slots=True)
class Resolved:
    """一条归档条目解析后可写入的形态：源路径、类型、日期与来源记录。"""

    source: Path
    type_id: int | None
    date: str | None
    download_id: int | None = None
    url: str | None = None


@dataclass(frozen=True, slots=True)
class ItemIssue:
    """一条条目的预检结论：ok 时带 `resolved` 供执行直接使用，否则只有 `reason`。"""

    index: int
    title: str
    resolved: Resolved | None = None
    reason: str | None = None

    @property
    def ok(self) -> bool:
        return self.reason is None


@dataclass(frozen=True, slots=True)
class Report:
    items: tuple[ItemIssue, ...]

    @property
    def ok(self) -> bool:
        return all(item.ok for item in self.items)

    @property
    def failed(self) -> tuple[ItemIssue, ...]:
        return tuple(item for item in self.items if not item.ok)

    def failures(self) -> list[dict[str, Any]]:
        return [
            {"index": item.index, "title": item.title, "reason": str(item.reason)}
            for item in self.failed
        ]


@dataclass(frozen=True, slots=True)
class ReplacePreview:
    """覆盖归档将删掉的东西：确认框与后端返回都用这份数字（R-019）。"""

    authors: tuple[str, ...]
    resources: int
    children: int
    files: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "authors": list(self.authors),
            "resources": self.resources,
            "children": self.children,
            "files": self.files,
        }


def check_items(
    conn: sqlite3.Connection,
    *,
    source: str,
    items: Sequence[models.ArchiveItemInput],
    data_dir: Path,
    archive_dir: Path,
) -> Report:
    """逐条预检：判定源与类型后按真实编号检查落点，全程只读。"""
    resolved: list[Resolved | None] = []
    reasons: list[str | None] = []
    for item in items:
        outcome, reason = _resolve_one(conn, source, item, data_dir, archive_dir)
        resolved.append(outcome)
        reasons.append(reason)
    _apply_move_check(conn, items, resolved, reasons, data_dir)
    return Report(
        tuple(
            ItemIssue(index, labels.label(item), resolved[index], reasons[index])
            for index, item in enumerate(items)
        )
    )


def _resolve_one(
    conn: sqlite3.Connection,
    source: str,
    item: models.ArchiveItemInput,
    data_dir: Path,
    archive_dir: Path,
) -> tuple[Resolved | None, str | None]:
    try:
        return resolve(conn, source, item, data_dir, archive_dir), None
    except _ERRORS as error:
        return None, str(error)


def _apply_move_check(
    conn: sqlite3.Connection,
    items: Sequence[models.ArchiveItemInput],
    resolved: list[Resolved | None],
    reasons: list[str | None],
    data_dir: Path,
) -> None:
    """按提交顺序预览编号（与真正归档时的分配顺序一致），再逐条检查落点是否可写。"""
    ready = [index for index, outcome in enumerate(resolved) if outcome is not None]
    if not ready:
        return
    pairs = [(items[index], resolved[index]) for index in ready]
    codes, failure = _preview_codes(conn, pairs)
    for position, index in enumerate(ready):
        if failure is not None:
            reasons[index] = failure
            continue
        outcome = resolved[index]
        if outcome is not None:
            reasons[index] = files.check_move(outcome.source, data_dir, codes[position])


def _preview_codes(
    conn: sqlite3.Connection,
    pairs: Sequence[tuple[models.ArchiveItemInput, Resolved | None]],
) -> tuple[list[str], str | None]:
    payload = [
        {
            "type_id": outcome.type_id if outcome else None,
            "children": [child.type_id for child in item.children],
        }
        for item, outcome in pairs
    ]
    try:
        codes = queries.preview_codes(conn, items=payload)["codes"]
    except _ERRORS as error:
        return [], str(error)
    return [str(code) for code in codes], None


def check_replace(
    conn: sqlite3.Connection, items: Sequence[models.ArchiveItemInput]
) -> ReplacePreview:
    """覆盖归档的影响面：哪些作者、将删多少一级/二级资源与磁盘条目（只读）。"""
    author_ids = sorted({item.author_id for item in items if item.author_id is not None})
    if not author_ids:
        return ReplacePreview((), 0, 0, 0)
    names = repository.author_names(conn, author_ids)
    root_ids = repository.list_root_ids_by_authors(conn, author_ids)
    counts = deletion_preview(conn, root_ids)
    return ReplacePreview(
        authors=tuple(names),
        resources=counts["resources"],
        children=counts["children"],
        files=counts["files"],
    )


def combine(
    conn: sqlite3.Connection,
    *,
    source: str,
    mode: str,
    items: Sequence[models.ArchiveItemInput],
    data_dir: Path,
    archive_dir: Path,
) -> dict[str, Any]:
    """执行前的完整预检：逐条结论 + 覆盖模式的影响面，一次返回给前端（R-019）。"""
    report = check_items(
        conn, source=source, items=items, data_dir=data_dir, archive_dir=archive_dir
    )
    replace = check_replace(conn, items) if mode == models.MODE_REPLACE else None
    return {
        "ok": report.ok,
        "issues": report.failures(),
        "replace": None if replace is None else replace.to_dict(),
    }


def resolve(
    conn: sqlite3.Connection,
    source: str,
    item: models.ArchiveItemInput,
    data_dir: Path,
    archive_dir: Path,
) -> Resolved:
    """把条目解析成可写入形态；任一项不满足就抛错，错误信息直接面向用户。"""
    resolved = (
        _resolve_download(conn, item)
        if source == models.SOURCE_DOWNLOAD
        else _resolve_scan(item, archive_dir)
    )
    models.require_title(item.title, resolved.source)
    validation.ensure_root_type(conn, resolved.type_id)
    validation.ensure_references(conn, item.author_id, item.correction_id)
    _ensure_children(conn, item, resolved)
    return resolved


def _resolve_download(conn: sqlite3.Connection, item: models.ArchiveItemInput) -> Resolved:
    if item.download_id is None:
        raise ArchiveInvalidError("下载来源必须提供 download_id")
    record = repository.get_download_record(conn, item.download_id)
    if record is None:
        raise ArchiveInvalidError(f"下载记录不存在: {item.download_id}")
    status = int(record["download_status_id"])
    if status == STATUS_ARCHIVED:
        raise ArchiveInvalidError("该下载记录已经是「已归档」状态")
    if status != STATUS_DOWNLOADED:
        raise ArchiveInvalidError("只有「待归档」状态的下载记录才能归档")
    raw_path = str(record.get("path") or "").strip()
    if not raw_path:
        raise ArchiveInvalidError("下载记录没有填写已下载路径")
    source = models.normalize_path(raw_path)
    if not source.exists():
        raise models.ArchiveValidationError(f"源路径不存在: {source}")
    return Resolved(
        source=source,
        type_id=item.type_id or labels.optional_int(record.get("type_id")),
        date=item.date or optional_text(record.get("date"), strip=True),
        download_id=int(record["id"]),
        url=str(record["url"]),
    )


def _resolve_scan(item: models.ArchiveItemInput, archive_dir: Path) -> Resolved:
    if not item.path:
        raise ArchiveInvalidError("扫描来源必须提供源路径")
    source = models.normalize_path(item.path)
    if not models.is_within(source, archive_dir):
        raise ArchiveInvalidError(f"扫描来源必须位于归档主目录内: {source}")
    if not source.exists():
        raise models.ArchiveValidationError(f"源路径不存在: {source}")
    return Resolved(source=source, type_id=item.type_id, date=item.date)


def _ensure_children(
    conn: sqlite3.Connection, item: models.ArchiveItemInput, resolved: Resolved
) -> None:
    """二级条目在搬文件之前就判定：源必须是目录、条目必须存在、类型不能越级。"""
    if not item.children:
        return
    if not resolved.source.is_dir():
        raise ArchiveInvalidError("单文件一级资源不能包含二级条目")
    for child in item.children:
        if not (resolved.source / child.name).exists():
            raise models.ArchiveValidationError(f"二级条目不存在: {child.name}")
        actual_type = child_type_id(conn, resolved.type_id, child.type_id)
        validation.ensure_child_type(conn, resolved.type_id, actual_type)
        validation.ensure_references(conn, child.author_id, child.correction_id)
