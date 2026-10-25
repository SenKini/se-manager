"""下载记录日志文案：首行「动作：对象」，其余按「执行前 / 执行后」列字段值。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence
from typing import Any

from se_manager.core.logfmt import entry, field, ref
from se_manager.features.log.application.writer import write_log


def created(conn: sqlite3.Connection, record: dict[str, Any]) -> None:
    write_log(
        conn,
        content=entry(
            f"新增下载记录：{record['url']}",
            after=[
                field("作者", record["author"]),
                field("类型", ref(record["type_label"], record["type_key"])),
                field("日期", record["date"]),
                field("状态", ref(record["status_label"], record["status_key"])),
                field("已下载路径", record["path"]),
                field("解压码", record["unzip_code"]),
                field("提取码", record["extraction_code"]),
                field("备注", record["remark"]),
            ],
        ),
    )


def edited(
    conn: sqlite3.Connection,
    url: str,
    before_rows: Sequence[str],
    after_rows: Sequence[str],
) -> None:
    if not after_rows:
        return
    write_log(conn, content=entry(f"编辑下载记录：{url}", before=before_rows, after=after_rows))


def deleted(conn: sqlite3.Connection, labels: dict[int, str], deleted: Iterable[int]) -> None:
    wanted = list(deleted)
    if not wanted:
        return
    write_log(
        conn,
        content=entry(
            f"删除下载记录：{len(wanted)} 条",
            before=[
                field("链接", labels[record_id]) for record_id in wanted if record_id in labels
            ],
        ),
    )


def status_changed(
    conn: sqlite3.Connection,
    action: str,
    urls: Sequence[str],
    *,
    before_status: str,
    after_status: str,
) -> None:
    write_log(
        conn,
        content=entry(
            f"{action}：{len(urls)} 条",
            before=[field("状态", before_status), *(field("链接", url) for url in urls)],
            after=[field("状态", after_status)],
        ),
    )
