"""批量分配封面：按文件路径查找同目录同名图或目录首图。"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Literal

from se_manager.core.values import optional_text
from se_manager.core.logstore import write_log
from se_manager.features.resource.application import logs, placement, queries
from se_manager.features.resource.application.errors import ValidationError
from se_manager.features.resource.infrastructure import repository

CoverMode = Literal["same_name", "first_in_dir"]

MODE_LABELS: dict[str, str] = {
    "same_name": "同目录同名图",
    "first_in_dir": "目录首图",
}


def assign_covers(
    conn: sqlite3.Connection, resource_ids: list[int], mode: CoverMode
) -> dict[str, Any]:
    """逐条查找并写入封面路径；查不到的记入 skipped，不影响其它条目。"""
    wanted = list(dict.fromkeys(resource_ids))
    if not wanted:
        raise ValidationError("请选择要分配封面的资源")
    updated: list[int] = []
    codes: list[str] = []
    skipped: list[dict[str, Any]] = []
    for resource_id in wanted:
        row = repository.get_resource(conn, resource_id)
        if row is None:
            skipped.append({"id": resource_id, "code": "", "reason": "资源不存在"})
            continue
        cover, reason = find_cover(conn, row, mode)
        if cover is None:
            skipped.append(
                {"id": resource_id, "code": str(row["code"]), "reason": reason or "未找到封面"}
            )
            continue
        repository.update_resource(conn, resource_id, {"cover_path": str(cover)})
        updated.append(resource_id)
        codes.append(str(row["code"]))
    if updated:
        write_log(
            conn, content=logs.covers_assigned(MODE_LABELS[mode], codes, skipped=len(skipped))
        )
    return {"updated": updated, "skipped": skipped}


def relocate_auto_cover(candidate: Path, *, source: Path, moved: Path) -> str:
    """把搬移前找到的自动封面换算到新位置；源目录外的同目录图保持原处。"""
    resolved = candidate.resolve()
    try:
        relative = resolved.relative_to(source.resolve())
    except ValueError:
        return str(resolved)
    return str((moved.resolve() / relative).resolve())


def find_auto_cover(path: Path) -> Path | None:
    """按资源自身形态找封面：目录取目录内首图，文件取同目录同名图。"""
    if not path.exists():
        return None
    if path.is_dir():
        directory, stem = path, None
    else:
        directory, stem = path.parent, path.stem
    try:
        candidates = _candidates(directory, stem)
    except OSError:
        return None
    if not candidates:
        return None
    return min(candidates, key=lambda item: item.name.lower()).resolve()


def find_cover(
    conn: sqlite3.Connection, row: sqlite3.Row, mode: CoverMode
) -> tuple[Path | None, str]:
    """按模式定位封面；返回 (路径, 未命中的原因)，路径为 None 时原因非空。"""
    raw = optional_text(row["file_path"])
    if raw is None:
        return None, "没有文件路径"
    try:
        path = placement.resolve_path(conn, raw)
    except Exception:  # 主目录未配置或已失效，相对路径无法解析
        return None, "无法解析文件路径"
    if not path.exists():
        return None, "文件路径不存在"
    directory, stem = _search_root(path, mode)
    try:
        candidates = _candidates(directory, stem)
    except OSError:
        return None, "无法读取目录"
    if not candidates:
        return None, "同目录下没有同名图片" if mode == "same_name" else "目录内没有图片"
    return min(candidates, key=lambda item: item.name.lower()), ""


def _search_root(path: Path, mode: CoverMode) -> tuple[Path, str | None]:
    """目录首图：目录取自身、文件取所在目录；同名图：在父目录里找同 stem 的图片。"""
    if mode == "first_in_dir":
        return (path if path.is_dir() else path.parent), None
    stem = path.name if path.is_dir() else path.stem
    return path.parent, stem


def _candidates(directory: Path, stem: str | None) -> list[Path]:
    found: list[Path] = []
    for item in directory.iterdir():
        if not item.is_file() or item.suffix.lower() not in queries.COVER_SUFFIXES:
            continue
        if stem is None or item.stem.lower() == stem.lower():
            found.append(item)
    return found
