"""覆盖归档：把旧文件暂存、删掉作者名下的一级资源，事务边界交给调用方（R-004）。

这里不再自己开事务：暂存（文件 rename）必须和「删行 + 写入新归档」落在同一个事务语义里，
由 `commands.execute_batch` 统一提交或回滚。
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from se_manager.core.logfmt import entry
from se_manager.core.logfmt import field as log_field
from se_manager.features.archive.application import staging
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import repository
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application import deletion


@dataclass(slots=True)
class Dropped:
    """覆盖前的删除结果；`staged` 交回调用方决定还原还是丢弃。"""

    staged: staging.Staged
    deleted: int = 0
    children: int = 0
    skipped: list[dict[str, Any]] = field(default_factory=list)


def drop_author_resources(
    conn: sqlite3.Connection,
    inputs: list[models.ArchiveItemInput],
    data_dir: Path,
) -> Dropped:
    """按作者整体覆盖：暂存其一级/二级文件后删除资源行（调用方已保证每条都选了作者）。"""
    author_ids = sorted({item.author_id for item in inputs if item.author_id is not None})
    root_ids = repository.list_root_ids_by_authors(conn, author_ids)
    staged = staging.stage(deletion.collect_paths(conn, root_ids), data_dir)
    result = deletion.delete_resources(conn, root_ids, delete_files=False) if root_ids else None
    deleted = len(result["deleted"]) if result else 0
    children = len(result["cascaded"]) if result else 0
    names = repository.author_names(conn, author_ids)
    write_log(
        conn,
        content=entry(
            "覆盖归档：删除原有资源",
            before=[
                log_field("作者", "、".join(names) if names else "无"),
                log_field("资源", f"{deleted} 条"),
                log_field("二级资源", f"{children} 条"),
                log_field("暂存文件", f"{len(staged.moved)} 项"),
            ],
        ),
    )
    return Dropped(staged=staged, deleted=deleted, children=children, skipped=staged.skipped)
