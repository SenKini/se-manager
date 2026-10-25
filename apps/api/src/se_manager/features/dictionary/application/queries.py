"""字典查询用例：组装三级树、按大类取下拉选项（R-039）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from typing import Any

from se_manager.features.dictionary.application.errors import DictNotFoundError
from se_manager.features.dictionary.domain.models import DEPTH_ITEM, DEPTH_ROOT, DictNode
from se_manager.features.dictionary.infrastructure import repository


def tree(conn: sqlite3.Connection) -> dict[str, Any]:
    """整棵树；大类与子项都按 id 升序（R-040 不提供排序）。"""
    grouped = _group_by_parent(repository.list_all(conn))
    roots = _build_nodes(grouped, None, DEPTH_ROOT)
    return {"count": len(roots), "roots": [node.to_dict() for node in roots]}


def list_options(conn: sqlite3.Connection, root_id: int) -> list[dict[str, Any]]:
    """某大类下的直接子项，供下拉使用（资源类型 / 修正情况 / 下载状态…）。"""
    root = repository.get_item(conn, root_id)
    if root is None or root["parent_id"] is not None:
        raise DictNotFoundError(f"字典大类不存在: {root_id}")
    return [
        {
            "id": int(row["id"]),
            "parent_id": root_id,
            "key": row["key"],
            "value": row["value"],
            "label": str(row["label"] or ""),
            "depth": DEPTH_ITEM,
            "builtin": DictNode.from_mapping(dict(row), depth=DEPTH_ITEM).builtin,
        }
        for row in repository.list_children(conn, root_id)
    ]


def _group_by_parent(rows: Sequence[sqlite3.Row]) -> dict[int | None, list[sqlite3.Row]]:
    grouped: dict[int | None, list[sqlite3.Row]] = {}
    for row in rows:
        parent_id = row["parent_id"]
        grouped.setdefault(None if parent_id is None else int(parent_id), []).append(row)
    return grouped


def _build_nodes(
    grouped: dict[int | None, list[sqlite3.Row]],
    parent_id: int | None,
    depth: int,
) -> list[DictNode]:
    return [
        DictNode(
            id=int(row["id"]),
            parent_id=parent_id,
            key=row["key"],
            value=row["value"],
            label=str(row["label"] or ""),
            depth=depth,
            children=tuple(_build_nodes(grouped, int(row["id"]), depth + 1)),
        )
        for row in grouped.get(parent_id, [])
    ]
