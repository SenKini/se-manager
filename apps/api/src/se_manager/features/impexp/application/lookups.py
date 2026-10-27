"""导入用的引用表：把中文标签解析成 id（只读，复用各 feature 的 application 查询）。"""

from __future__ import annotations

import sqlite3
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
BACKUP_DIR_TYPE_ID = 404


@dataclass(slots=True)
class Lookups:
    resource_types: dict[str, int]
    resource_type_labels: dict[int, str]
    author_types: dict[str, int]
    corrections: dict[str, int]
    favorite_statuses: dict[str, int]
    download_statuses: dict[str, int]
    authors: dict[str, int]
    resources: dict[str, dict[str, Any]]
    downloads: dict[str, dict[str, Any]]

    def field_definitions(
        self, conn: sqlite3.Connection, type_id: int
    ) -> dict[str, dict[str, Any]]:
        """某资源类型可用的扩展字段，按 label 索引（R-055）。"""
        definitions = field_queries.applicable_definitions(conn, type_id)
        return {str(item["label"]): item for item in definitions.values()}


def build(conn: sqlite3.Connection) -> Lookups:
    type_rows = resource_queries.type_options(conn)
    return Lookups(
        resource_types={str(row["label"]): int(row["id"]) for row in type_rows},
        resource_type_labels={int(row["id"]): str(row["label"]) for row in type_rows},
        author_types=_labels(conn, RESOURCE_TYPE_ROOT_ID),
        corrections=_labels(conn, CORRECTION_ROOT_ID),
        favorite_statuses=_labels(conn, FAVORITE_STATUS_ROOT_ID),
        download_statuses=_labels(conn, DOWNLOAD_STATUS_ROOT_ID),
        authors={str(row["name"]): int(row["id"]) for row in author_queries.list_options(conn)},
        resources=resource_queries.code_index(conn),
        downloads={str(item["url"]): dict(item) for item in download_queries.export_rows(conn)},
    )


def _labels(conn: sqlite3.Connection, root_id: int) -> dict[str, int]:
    try:
        rows = dictionary_queries.list_options(conn, root_id)
    except Exception:  # 字典大类被删时不阻断导入
        return {}
    return {str(row["label"]): int(row["id"]) for row in rows}


def backup_dir(conn: sqlite3.Connection, fallback: str) -> str:
    """覆盖导入的备份目录，与「主动备份」共用同一套解析规则。"""
    return str(config_queries.backup_dir(conn, Path(fallback)))
