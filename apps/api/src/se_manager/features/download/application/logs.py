"""下载记录日志文案：统一「动作：对象 + 字段：值」格式。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence
from typing import Any

from se_manager.core.logfmt import block, note, ref
from se_manager.features.log.application.writer import write_log


def created(conn: sqlite3.Connection, record: dict[str, Any]) -> None:
    write_log(
        conn,
        content=block(
            f"新增下载记录：{record['url']}",
            [
                note("作者", record["author"]),
                note("类型", ref(record["type_label"], record["type_key"])),
                note("日期", record["date"]),
                note("状态", ref(record["status_label"], record["status_key"])),
                note("已下载路径", record["path"]),
                note("解压码", record["unzip_code"]),
                note("提取码", record["extraction_code"]),
                note("备注", record["remark"]),
            ],
        ),
    )


def edited(conn: sqlite3.Connection, url: str, parts: Sequence[str]) -> None:
    if not parts:
        return
    write_log(conn, content=block(f"编辑下载记录：{url}", parts))


def deleted(conn: sqlite3.Connection, labels: dict[int, str], deleted: Iterable[int]) -> None:
    wanted = list(deleted)
    if not wanted:
        return
    write_log(
        conn,
        content=block(
            f"删除下载记录：{len(wanted)} 条",
            [note("链接", labels[record_id]) for record_id in wanted if record_id in labels],
        ),
    )


def status_changed(conn: sqlite3.Connection, title: str, urls: Sequence[str]) -> None:
    write_log(
        conn,
        content=block(f"{title}：{len(urls)} 条", [note("链接", url) for url in urls]),
    )
