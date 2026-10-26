"""外键引用存在性查询：作者与资源类型（修正情况）。

资源写入前先查引用是否存在，避免落库时抛 sqlite3.IntegrityError 变成 500。
"""

from __future__ import annotations

import sqlite3


def author_exists(conn: sqlite3.Connection, author_id: int) -> bool:
    row = conn.execute("SELECT 1 AS ok FROM author WHERE id = ?", (author_id,)).fetchone()
    return row is not None


def type_exists(conn: sqlite3.Connection, type_id: int) -> bool:
    row = conn.execute("SELECT 1 AS ok FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    return row is not None
