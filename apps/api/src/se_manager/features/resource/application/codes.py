"""编号分配：前缀取资源类型 key，首次出现按 resource 表现存最大号补算（R-017）。"""

from __future__ import annotations

import sqlite3

from se_manager.features.resource.domain.codes import (
    FALLBACK_PREFIX,
    compose_code,
    split_code,
)


def prefix_for_type(conn: sqlite3.Connection, type_id: int | None) -> str:
    if type_id is None:
        return FALLBACK_PREFIX
    row = conn.execute("SELECT key FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    if row is None or not row["key"]:
        return FALLBACK_PREFIX
    # 编号前缀与字典 key 保持完全一致（含大小写）：606 的 key 是小写 episode，
    # 编码就应是 episode_000001，不再强制转大写。
    return str(row["key"])


def allocate_code(conn: sqlite3.Connection, type_id: int | None) -> str:
    """分配下一个编号。

    在调用方的事务内执行：流水号先占位再落库，资源写入失败时随事务一起回滚，
    因此不会出现「号被吃掉」的情况；删除资源不会回收流水号。
    """
    prefix = prefix_for_type(conn, type_id)
    inserted = conn.execute(
        "INSERT OR IGNORE INTO resource_code_sequence (prefix, last_serial) VALUES (?, 0)",
        (prefix,),
    ).rowcount
    if inserted:
        existing = _max_existing_serial(conn, prefix)
        if existing:
            conn.execute(
                "UPDATE resource_code_sequence SET last_serial = ? WHERE prefix = ?",
                (existing, prefix),
            )
    row = conn.execute(
        "UPDATE resource_code_sequence SET last_serial = last_serial + 1 "
        "WHERE prefix = ? RETURNING last_serial",
        (prefix,),
    ).fetchone()
    if row is None:
        raise RuntimeError(f"编号流水号分配失败: {prefix}")
    return compose_code(prefix, int(row["last_serial"]))


def peek_code(conn: sqlite3.Connection, type_id: int | None, *, offset: int = 0) -> str:
    """只读预览下一个编号，不推进流水号（归档清单预览用）。"""
    prefix = prefix_for_type(conn, type_id)
    row = conn.execute(
        "SELECT last_serial FROM resource_code_sequence WHERE prefix = ?", (prefix,)
    ).fetchone()
    last = int(row["last_serial"]) if row is not None else _max_existing_serial(conn, prefix)
    return compose_code(prefix, last + 1 + offset)


def _max_existing_serial(conn: sqlite3.Connection, prefix: str) -> int:
    rows = conn.execute(
        "SELECT code FROM resource WHERE code LIKE ?",
        (f"{prefix}_%",),
    ).fetchall()
    serials: list[int] = []
    for row in rows:
        try:
            found_prefix, serial = split_code(str(row["code"]))
        except ValueError:
            continue
        if found_prefix == prefix:
            serials.append(serial)
    return max(serials, default=0)
