"""按文件名顺序执行 SQL 迁移，已执行版本记录在 schema_migration 表。"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

MIGRATION_TABLE = "schema_migration"


def applied_versions(conn: sqlite3.Connection) -> set[str]:
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS {MIGRATION_TABLE} ("
        "version TEXT PRIMARY KEY, "
        "applied_at TEXT NOT NULL"
        ")"
    )
    return {row[0] for row in conn.execute(f"SELECT version FROM {MIGRATION_TABLE}")}


def apply_migrations(conn: sqlite3.Connection, migrations_dir: Path) -> list[str]:
    """执行未应用的迁移，返回本次新应用的版本列表。"""
    if not migrations_dir.is_dir():
        raise FileNotFoundError(f"迁移目录不存在: {migrations_dir}")

    done = applied_versions(conn)
    newly_applied: list[str] = []
    for path in sorted(migrations_dir.glob("*.sql")):
        if path.name in done:
            continue
        conn.executescript(path.read_text(encoding="utf-8"))
        conn.execute(
            f"INSERT INTO {MIGRATION_TABLE} (version, applied_at) VALUES (?, ?)",
            (path.name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        newly_applied.append(path.name)
    return newly_applied
