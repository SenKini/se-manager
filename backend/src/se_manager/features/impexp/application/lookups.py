"""导入用的引用表：把中文标签或 id 解析成 id（只读，复用各 feature 的查询）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from se_manager.features.author.application import queries as author_queries
from se_manager.features.config.application import queries as config_queries
from se_manager.features.dictionary.application import queries as dictionary_queries
from se_manager.features.download.application import queries as download_queries
from se_manager.features.field.application import queries as field_queries
from se_manager.features.resource.application import queries as resource_queries

RESOURCE_TYPE_ROOT_ID = 2
DOWNLOAD_STATUS_ROOT_ID = 1
CORRECTION_ROOT_ID = 5
FAVORITE_STATUS_ROOT_ID = 6


@dataclass(frozen=True, slots=True)
class RefIndex:
    """一张引用表：标签、别名与 id 都能解析；导出时用 id 反查标签。"""

    by_label: dict[str, int]
    by_id: dict[int, str]
    by_folded: dict[str, int]

    @classmethod
    def from_rows(
        cls,
        rows: Sequence[Mapping[str, Any]],
        *,
        label_key: str = "label",
        alt_keys: Sequence[str] = (),
    ) -> RefIndex:
        by_label: dict[str, int] = {}
        by_id: dict[int, str] = {}
        by_folded: dict[str, int] = {}
        for row in rows:
            try:
                key = int(row["id"])
            except (KeyError, TypeError, ValueError):
                continue
            label = str(row.get(label_key) or "").strip()
            if not label or key in by_id:
                continue
            by_id[key] = label
            by_label.setdefault(label, key)
            by_folded.setdefault(label.casefold(), key)
            for alt in alt_keys:
                alias = str(row.get(alt) or "").strip()
                if alias:
                    by_label.setdefault(alias, key)
                    by_folded.setdefault(alias.casefold(), key)
        return cls(by_label=by_label, by_id=by_id, by_folded=by_folded)

    def resolve(self, raw: object) -> int | None:
        """先按名称/别名匹配，再按数字 id 匹配；两者都不中返回 None。"""
        text = "" if raw is None else str(raw).strip()
        if not text:
            return None
        found = self.by_label.get(text)
        if found is not None:
            return found
        found = self.by_folded.get(text.casefold())
        if found is not None:
            return found
        if text.isdigit() and int(text) in self.by_id:
            return int(text)
        return None

    def label(self, key: object) -> str | None:
        if key is None or key == "":
            return None
        try:
            return self.by_id.get(int(str(key)))
        except ValueError:
            return str(key)

    def options(self) -> tuple[str, ...]:
        return tuple(self.by_id.values())


@dataclass(slots=True)
class Lookups:
    resource_types: RefIndex
    author_types: RefIndex
    corrections: RefIndex
    favorite_statuses: RefIndex
    download_statuses: RefIndex
    authors: RefIndex
    resources: dict[str, dict[str, Any]]
    downloads: dict[str, dict[str, Any]]

    def ref(self, source: str | None) -> RefIndex | None:
        if source is None:
            return None
        return {
            "resource_type": self.resource_types,
            "author_type": self.author_types,
            "correction": self.corrections,
            "favorite_status": self.favorite_statuses,
            "download_status": self.download_statuses,
            "author": self.authors,
        }.get(source)

    def field_definitions(
        self, conn: sqlite3.Connection, type_id: int
    ) -> dict[str, dict[str, Any]]:
        """某资源类型可用的扩展字段，按 label 索引（R-055）。"""
        definitions = field_queries.applicable_definitions(conn, type_id)
        return {str(item["label"]): item for item in definitions.values()}


def build(conn: sqlite3.Connection) -> Lookups:
    type_rows = [dict(row) for row in resource_queries.type_options(conn)]
    return Lookups(
        resource_types=RefIndex.from_rows(type_rows, alt_keys=("key", "value")),
        author_types=_refs(conn, RESOURCE_TYPE_ROOT_ID),
        corrections=_refs(conn, CORRECTION_ROOT_ID),
        favorite_statuses=_refs(conn, FAVORITE_STATUS_ROOT_ID),
        download_statuses=_refs(conn, DOWNLOAD_STATUS_ROOT_ID),
        authors=RefIndex.from_rows(
            [dict(row) for row in author_queries.list_options(conn)], label_key="name"
        ),
        resources=resource_queries.code_index(conn),
        downloads={str(item["url"]): dict(item) for item in download_queries.export_rows(conn)},
    )


def _refs(conn: sqlite3.Connection, root_id: int) -> RefIndex:
    try:
        rows = [dict(row) for row in dictionary_queries.list_options(conn, root_id)]
    except Exception:  # 字典大类被删时不阻断导入
        return RefIndex.from_rows([])
    return RefIndex.from_rows(rows)


def backup_dir(conn: sqlite3.Connection, fallback: str) -> str:
    """覆盖导入的备份目录，与「主动备份」共用同一套解析规则。"""
    return str(config_queries.backup_dir(conn, Path(fallback)))
