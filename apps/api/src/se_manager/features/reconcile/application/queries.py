"""对账读用例：目录扫描 + 五类差异比对（R-035 – R-037）。

只读：仅调用仓储的 SELECT 与文件系统遍历，不写任何业务表。
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from se_manager.features.reconcile.domain import models
from se_manager.features.reconcile.infrastructure import repository, scanner

# 资源最多两级：一级资源目录 + 其直接子项，第三层不再扫描。
SCAN_MAX_DEPTH = 2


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
    resources_by_id = {int(row["id"]): row for row in resources}

    scan = scanner.scan_tree(
        root,
        on_progress=on_progress,
        is_cancelled=is_cancelled,
        max_depth=SCAN_MAX_DEPTH,
    )
    entries = scan.entries

    diffs: dict[str, list[models.DiffItem]] = {kind: [] for kind in models.KINDS}
    diffs[models.KIND_FILE_MISSING].extend(_missing_files(resources))
    diffs[models.KIND_UNREGISTERED].extend(_unregistered(entries, resources))
    diffs[models.KIND_DUPLICATE_CODE].extend(_duplicate_codes(resources))
    diffs[models.KIND_SEQUENCE].extend(_sequence_anomalies(conn, resources))
    diffs[models.KIND_ORPHAN_EXTRA].extend(
        _orphan_extras(repository.list_orphan_extras(conn), resources_by_id)
    )
    return {
        "cancelled": scan.cancelled,
        "scanned": len(entries),
        "skipped_dirs": scan.skipped_dirs,
        "diffs": {kind: [item.to_dict() for item in items] for kind, items in diffs.items()},
    }


def _normalize(path: str) -> str:
    return os.path.normcase(str(Path(path)))


def _path_set(resources: list[dict[str, Any]]) -> set[str]:
    return {
        _normalize(str(row["file_path"])) for row in resources if row["file_path"] not in (None, "")
    }


def _is_covered(path: str, registered: set[str]) -> bool:
    normalized = _normalize(path)
    if normalized in registered:
        return True
    return any(_normalize(str(parent)) in registered for parent in Path(path).parents)


def _missing_files(resources: list[dict[str, Any]]) -> list[models.DiffItem]:
    items: list[models.DiffItem] = []
    for row in resources:
        raw = row["file_path"]
        if raw in (None, ""):
            continue
        path = Path(str(raw))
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


def _unregistered(
    entries: list[scanner.ScannedEntry], resources: list[dict[str, Any]]
) -> list[models.DiffItem]:
    registered = _path_set(resources)
    items: list[models.DiffItem] = []
    for entry in entries:
        if _is_covered(entry.path, registered):
            continue
        items.append(
            models.DiffItem(
                kind=models.KIND_UNREGISTERED,
                path=entry.path,
                reason="磁盘存在但数据库无对应记录",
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
