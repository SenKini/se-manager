from __future__ import annotations

import pytest

from se_manager.core.config import Settings
from se_manager.core.db import Database

EXPECTED_MIGRATIONS = [
    "0001_schema.sql",
    "0002_seed.sql",
    "0003_download_record_path.sql",
    "0004_config_log_type.sql",
]


def _database(settings: Settings) -> Database:
    return Database(settings.database_path, settings.migrations_dir)


def test_initialize_applies_all_migrations(settings: Settings) -> None:
    database = _database(settings)

    assert database.initialize() == EXPECTED_MIGRATIONS
    assert database.initialize() == []


def test_schema_contains_download_path(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(download_record)")}
        seed_count = conn.execute("SELECT COUNT(*) FROM resource_type").fetchone()[0]

    assert "path" in columns
    assert seed_count > 0


def test_sqlite_foreign_keys_enabled(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0]

    assert enabled == 1


def test_missing_migrations_dir_raises(settings: Settings) -> None:
    missing = settings.data_dir / "missing"
    database = Database(settings.data_dir / "x.db", missing)

    with pytest.raises(FileNotFoundError, match="迁移目录不存在"):
        database.initialize()
