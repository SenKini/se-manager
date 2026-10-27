"""删除作者：资源与数据目录内的文件一并删除，逐条给跳过原因（R-007）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import field as dc_field
from typing import Any

from se_manager.core.logfmt import entry, field
from se_manager.features.author.application.errors import AuthorValidationError
from se_manager.features.author.infrastructure import repository
from se_manager.features.log.application.writer import write_log
from se_manager.features.resource.application import deletion as resource_deletion


@dataclass(slots=True)
class Tally:
    """删除过程中的累加项，避免用例函数里铺开一屏局部变量。"""

    deleted: list[int] = dc_field(default_factory=list)
    skipped: list[dict[str, Any]] = dc_field(default_factory=list)
    labels: list[str] = dc_field(default_factory=list)
    root_total: int = 0
    child_total: int = 0
    types_total: int = 0
    files_deleted: list[str] = dc_field(default_factory=list)
    files_skipped: list[dict[str, Any]] = dc_field(default_factory=list)


def delete_authors(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise AuthorValidationError("请选择要删除的作者")
    tally = Tally()
    for author_id in wanted:
        _delete_one(conn, author_id, tally)
    if tally.deleted:
        summary = f"删除作者：{'、'.join(tally.labels)}"
        write_log(conn, content=entry(summary, before=_rows(tally)))
    return {
        "deleted": tally.deleted,
        "skipped": tally.skipped,
        "root_resources": tally.root_total,
        "child_resources": tally.child_total,
        "files_deleted": tally.files_deleted,
        "files_skipped": tally.files_skipped,
    }


def _delete_one(conn: sqlite3.Connection, author_id: int, tally: Tally) -> None:
    row = repository.get_author(conn, author_id)
    if row is None:
        tally.skipped.append({"id": author_id, "name": "", "reason": "作者不存在"})
        return
    removed = resource_deletion.delete_resources(
        conn, repository.list_root_ids(conn, author_id), delete_files=True
    )
    tally.types_total += repository.delete_author_only(conn, author_id)
    tally.deleted.append(author_id)
    tally.labels.append(str(row["name"]))
    tally.root_total += len(removed["deleted"])
    tally.child_total += len(removed["cascaded"])
    tally.files_deleted.extend(removed["files_deleted"])
    tally.files_skipped.extend(removed["files_skipped"])


def _rows(tally: Tally) -> list[str]:
    rows = [
        field("一级资源", f"{tally.root_total} 条"),
        field("二级资源", f"{tally.child_total} 条"),
        field("作者类型", f"{tally.types_total} 条"),
        field("已删除文件", f"{len(tally.files_deleted)} 项"),
    ]
    if tally.files_skipped:
        rows.append(field("跳过文件", f"{len(tally.files_skipped)} 项"))
        rows.extend(
            field("跳过原因", f"{item['path']}（{item['reason']}）") for item in tally.files_skipped
        )
    if tally.skipped:
        rows.append(field("跳过", f"{len(tally.skipped)} 项"))
        rows.extend(
            field("跳过原因", f"{item['name'] or item['id']}（{item['reason']}）")
            for item in tally.skipped
        )
    return rows
