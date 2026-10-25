"""对账读用例：目录扫描 + 五类差异比对（R-035 – R-037）。

只读：仅调用仓储的 SELECT 与文件系统遍历，不写任何业务表。

匹配规则：
- 一级条目按资源编号匹配（目录名，或文件名去掉扩展名），其次回退到 resource.file_path；
- 只有匹配到的一级资源在库里存在二级资源时，才进入它的目录再扫描一层；
  没有二级资源的目录不再向下扫描，避免把目录内部的附属文件误报成未登记。
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from se_manager.features.reconcile.domain import models
from se_manager.features.reconcile.infrastructure import repository, scanner

# 一次扫描的层数：一级条目，或某个一级资源目录内的直接子项，最多两层。
ENTRY_DEPTH = 1


def collect(
    conn: sqlite3.Connection,
    root: Path,
    scope: models.Scope,
    *,
    on_progress: Callable[[int, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """扫描 root 并返回五类差异；cancelled=True 时结果只含已扫描部分。"""
    resources = repository.list_resources(conn, scope)
    roots = [row for row in resources if int(row["level"]) == 0]
    children = _children_by_parent(resources)
    resources_by_id = {int(row["id"]): row for row in resources}

    scanned, cancelled, skipped, unregistered, present_ids = _scan(
        roots,
        children,
        root,
        on_progress=on_progress,
        is_cancelled=is_cancelled,
    )

    diffs: dict[str, list[models.DiffItem]] = {kind: [] for kind in models.KINDS}
    diffs[models.KIND_FILE_MISSING].extend(_missing_files(roots, present_ids))
    diffs[models.KIND_UNREGISTERED].extend(unregistered)
    diffs[models.KIND_DUPLICATE_CODE].extend(_duplicate_codes(resources))
    diffs[models.KIND_SEQUENCE].extend(_sequence_anomalies(conn, resources))
    diffs[models.KIND_ORPHAN_EXTRA].extend(
        _orphan_extras(repository.list_orphan_extras(conn), resources_by_id)
    )
    return {
        "cancelled": cancelled,
        "scanned": scanned,
        "skipped_dirs": skipped,
        "diffs": {kind: [item.to_dict() for item in items] for kind, items in diffs.items()},
    }


def _scan(
    roots: list[dict[str, Any]],
    children: dict[int, list[dict[str, Any]]],
    root: Path,
    *,
    on_progress: Callable[[int, str], None] | None,
    is_cancelled: Callable[[], bool] | None,
) -> tuple[int, bool, list[str], list[models.DiffItem], set[int]]:
    """扫描顶层条目；只有匹配到且有二级资源时才进入该目录再扫一层。"""
    top = scanner.scan_tree(
        root,
        on_progress=_reporter(on_progress, 0),
        is_cancelled=is_cancelled,
        max_depth=ENTRY_DEPTH,
    )
    scanned = len(top.entries)
    skipped = list(top.skipped_dirs)
    cancelled = top.cancelled
    unregistered: list[models.DiffItem] = []
    present: set[int] = set()

    by_code = _code_index(roots)
    for entry in top.entries:
        resource = _match_resource(entry, by_code, roots)
        if resource is None:
            unregistered.append(_unregistered(entry))
            continue
        present.add(int(resource["id"]))
        child_rows = children.get(int(resource["id"]), [])
        if cancelled or not entry.is_dir or not child_rows:
            continue
        deeper = scanner.scan_tree(
            Path(entry.path),
            on_progress=_reporter(on_progress, scanned),
            is_cancelled=is_cancelled,
            max_depth=ENTRY_DEPTH,
        )
        scanned += len(deeper.entries)
        skipped.extend(deeper.skipped_dirs)
        unregistered.extend(
            _unregistered(item) for item in deeper.entries if _match_child(item, child_rows) is None
        )
        if deeper.cancelled:
            cancelled = True
            break
    return scanned, cancelled, skipped, unregistered, present


def _reporter(
    on_progress: Callable[[int, str], None] | None, base: int
) -> Callable[[int, str], None] | None:
    if on_progress is None:
        return None
    return lambda count, current: on_progress(base + count, current)


def _children_by_parent(resources: list[dict[str, Any]]) -> dict[int, list[dict[str, Any]]]:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for row in resources:
        if int(row["level"]) != 1 or row["parent_id"] is None:
            continue
        grouped.setdefault(int(row["parent_id"]), []).append(row)
    return grouped


def _code_index(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for row in rows:
        code = _text(row["code"])
        if code:
            index.setdefault(code, row)
    return index


def _entry_code(entry: scanner.ScannedEntry) -> str:
    """目录名即编号；单文件取去掉扩展名的文件名（归档按编号命名，R-006）。"""
    name = Path(entry.path).name
    return name if entry.is_dir else (Path(name).stem or name)


def _normalize(path: str) -> str:
    return os.path.normcase(str(Path(path)))


def _match_resource(
    entry: scanner.ScannedEntry,
    by_code: dict[str, dict[str, Any]],
    roots: list[dict[str, Any]],
) -> dict[str, Any] | None:
    found = by_code.get(_entry_code(entry))
    if found is not None:
        return found
    target = _normalize(entry.path)
    for row in roots:
        raw = _text(row["file_path"])
        if raw and _normalize(raw) == target:
            return row
    return None


def _match_child(
    entry: scanner.ScannedEntry, child_rows: list[dict[str, Any]]
) -> dict[str, Any] | None:
    code = _entry_code(entry)
    name = Path(entry.path).name
    target = _normalize(entry.path)
    for row in child_rows:
        if _text(row["code"]) == code:
            return row
        raw = _text(row["file_path"])
        if raw and (_normalize(raw) == target or Path(raw).name == name):
            return row
    return None


def _unregistered(entry: scanner.ScannedEntry) -> models.DiffItem:
    return models.DiffItem(
        kind=models.KIND_UNREGISTERED,
        path=entry.path,
        reason="磁盘存在但数据库无对应记录",
    )


def _missing_files(roots: list[dict[str, Any]], present_ids: set[int]) -> list[models.DiffItem]:
    items: list[models.DiffItem] = []
    for row in roots:
        if int(row["id"]) in present_ids:
            continue
        raw = _text(row["file_path"])
        if raw in (None, ""):
            continue
        path = Path(raw)
        if path.exists():
            continue
        reason = "目录不存在" if path.suffix == "" else "文件不存在"
        items.append(
            models.DiffItem(
                kind=models.KIND_FILE_MISSING,
                code=_text(row["code"]),
                title=_text(row["title"]),
                path=str(path),
                reason=reason,
            )
        )
    return items


def _duplicate_codes(resources: list[dict[str, Any]]) -> list[models.DiffItem]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in resources:
        grouped.setdefault(str(row["code"]), []).append(row)
    items: list[models.DiffItem] = []
    for code, rows in grouped.items():
        if len(rows) < 2:
            continue
        for row in rows:
            items.append(
                models.DiffItem(
                    kind=models.KIND_DUPLICATE_CODE,
                    code=code,
                    title=_text(row["title"]),
                    path=_text(row["file_path"]),
                    reason=f"编号重复（共 {len(rows)} 条）",
                )
            )
    return items


def _sequence_anomalies(
    conn: sqlite3.Connection, resources: list[dict[str, Any]]
) -> list[models.DiffItem]:
    serials: dict[str, int] = {}
    for row in resources:
        prefix, serial = _split_code(str(row["code"]))
        if prefix is None or serial is None:
            continue
        serials[prefix] = max(serials.get(prefix, 0), serial)
    labels = {row["prefix"]: row["last_serial"] for row in repository.list_sequences(conn)}
    items: list[models.DiffItem] = []
    for prefix, last_serial in labels.items():
        max_serial = serials.get(prefix)
        if max_serial is None or max_serial <= int(last_serial):
            continue
        items.append(
            models.DiffItem(
                kind=models.KIND_SEQUENCE,
                code=prefix,
                path=None,
                reason=f"last_serial={int(last_serial)} 小于现存最大流水号 {max_serial}",
            )
        )
    return items


def _split_code(code: str) -> tuple[str | None, int | None]:
    prefix, separator, suffix = code.rpartition("_")
    if not separator or not prefix or not suffix.isdigit():
        return None, None
    return prefix, int(suffix)


def _orphan_extras(
    rows: list[dict[str, Any]], resources_by_id: dict[int, dict[str, Any]]
) -> list[models.DiffItem]:
    items: list[models.DiffItem] = []
    for row in rows:
        resource = resources_by_id.get(int(row["resource_id"]))
        code = _text(resource["code"]) if resource else None
        title = _text(resource["title"]) if resource else None
        if row["resource_code"] is None:
            reason = f"扩展值指向不存在的资源（resource_id={int(row['resource_id'])}）"
        else:
            reason = f"扩展值指向不存在的字段（field_id={int(row['field_id'])}）"
        items.append(
            models.DiffItem(
                kind=models.KIND_ORPHAN_EXTRA,
                code=code,
                title=title,
                path=None,
                reason=reason,
            )
        )
    return items


def _text(value: object) -> str | None:
    return None if value is None else str(value)
