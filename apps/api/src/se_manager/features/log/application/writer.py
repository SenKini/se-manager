"""日志写入：与业务写用例共用同一个连接和事务。"""

from __future__ import annotations

import sqlite3
from datetime import datetime

from se_manager.features.log.infrastructure import repository

LOG_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

LEVELS = ("INFO", "WARN", "ERROR")


def write_log(conn: sqlite3.Connection, *, type: str = "INFO", content: str) -> None:
    level = type.upper()
    if level not in LEVELS:
        raise ValueError(f"未知日志级别: {type}")
    repository.insert_log(
        conn,
        time=datetime.now().strftime(LOG_TIME_FORMAT),
        level=level,
        content=content,
    )
