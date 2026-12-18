"""SQL 迁移：基础迁移按文件名执行一次，增量脚本每次启动都执行。"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from se_manager.core.errors import AppError

MIGRATION_TABLE = "schema_migration"
INCREMENTAL_FILE = "incremental.sql"
DUPLICATE_SAMPLE_SIZE = 5


def applied_versions(conn: sqlite3.Connection) -> set[str]:
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS {MIGRATION_TABLE} ("
        "version TEXT PRIMARY KEY, "
        "applied_at TEXT NOT NULL"
        ")"
    )
    return {row[0] for row in conn.execute(f"SELECT version FROM {MIGRATION_TABLE}")}


def apply_migrations(conn: sqlite3.Connection, migrations_dir: Path) -> list[str]:
    """执行未应用的基础迁移与增量脚本，返回本次新应用的基础迁移文件列表。"""
    if not migrations_dir.is_dir():
        raise FileNotFoundError(f"迁移目录不存在: {migrations_dir}")

    done = applied_versions(conn)
    newly_applied: list[str] = []
    for path in sorted(migrations_dir.glob("*.sql")):
        if path.name == INCREMENTAL_FILE or path.name in done:
            continue
        conn.executescript(path.read_text(encoding="utf-8"))
        conn.execute(
            f"INSERT INTO {MIGRATION_TABLE} (version, applied_at) VALUES (?, ?)",
            (path.name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        newly_applied.append(path.name)
    # 启动自检：确认存量编号没有重复，再补齐编号唯一索引，发现冲突直接报错。
    ensure_unique_codes(conn)
    _apply_incremental(conn, migrations_dir)
    return newly_applied


def ensure_unique_codes(conn: sqlite3.Connection) -> None:
    """启动自检：`resource.code` 必须全局唯一，并补齐唯一索引。

    发现存量重复时不自动改号（编号由业务定义，改号会破坏已归档的文件名），
    直接抛错阻止启动，由使用者自行清理后再启动。
    """
    if not _has_table(conn, "resource"):
        return
    rows = conn.execute(
        "SELECT code, GROUP_CONCAT(id, '、') AS ids FROM resource "
        "GROUP BY code HAVING COUNT(*) > 1 ORDER BY MIN(id)"
    ).fetchall()
    if rows:
        raise AppError(_duplicate_message(rows))
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_resource_code_unique ON resource (code)"
    )
    conn.commit()


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
        ).fetchone()
        is not None
    )


def _duplicate_message(rows: list[sqlite3.Row]) -> str:
    samples = "；".join(f"{row['code']}（id {row['ids']}）" for row in rows[:DUPLICATE_SAMPLE_SIZE])
    rest = len(rows) - DUPLICATE_SAMPLE_SIZE
    tail = f"，另有 {rest} 个未列出" if rest > 0 else ""
    return (
        f"检测到 {len(rows)} 个重复编号，已拒绝启动：{samples}{tail}。请删除或改正重复数据后重试。"
    )


def _apply_incremental(conn: sqlite3.Connection, migrations_dir: Path) -> None:
    """增量脚本每次都重跑一遍，靠语句自身的幂等性保证安全。"""
    path = migrations_dir / INCREMENTAL_FILE
    if not path.is_file():
        return
    conn.executescript(path.read_text(encoding="utf-8"))
    conn.commit()
