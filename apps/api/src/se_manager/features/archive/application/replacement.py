"""覆盖归档：删除本次涉及作者名下的全部一级资源（连同文件），再用归档条目覆盖。"""

from __future__ import annotations

from se_manager.core.db import Database
from se_manager.core.logfmt import entry, field
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.archive.infrastructure import repository
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application.deletion import delete_resources


def drop_author_resources(database: Database, inputs: list[models.ArchiveItemInput]) -> int:
    """按作者整体覆盖：每条都必须选作者，返回删掉的一级资源数量（迭代第 2 条）。"""
    author_ids = sorted({item.author_id for item in inputs if item.author_id is not None})
    if len(author_ids) != len({item.author_id for item in inputs}):
        raise ArchiveInvalidError("覆盖归档要求每条都选择作者")
    with database.transaction() as conn:
        names = repository.author_names(conn, author_ids)
        resource_ids = repository.list_root_ids_by_authors(conn, author_ids)
        deleted = delete_resources(conn, resource_ids) if resource_ids else {"deleted": []}
        write_log(
            conn,
            content=entry(
                "覆盖归档：删除原有资源",
                before=[
                    field("作者", "、".join(names) if names else "无"),
                    field("资源", f"{len(deleted['deleted'])} 条"),
                ],
            ),
        )
    return len(deleted["deleted"])
