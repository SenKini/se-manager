from __future__ import annotations

from pathlib import Path

import pytest

from se_manager.core.config import Settings
from se_manager.core.db import Database

EXPECTED_MIGRATIONS = [
    "0001_schema.sql",
    "0002_seed.sql",
]


def _database(settings: Settings) -> Database:
    return Database(settings.database_path, settings.migrations_dir)


def test_initialize_applies_all_migrations(settings: Settings) -> None:
    database = _database(settings)

    assert database.initialize() == EXPECTED_MIGRATIONS
    assert database.initialize() == []


def test_schema_contains_download_path_and_config_log_type(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(download_record)")}
        seed_count = conn.execute("SELECT COUNT(*) FROM resource_type").fetchone()[0]
        log_type = conn.execute("SELECT label FROM resource_type WHERE id = 403").fetchone()

    assert "path" in columns
    assert seed_count > 0
    assert log_type is not None and log_type["label"] == "日志"


def test_sqlite_foreign_keys_enabled(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0]

    assert enabled == 1


def test_incremental_runs_on_every_initialize(tmp_path: Path) -> None:
    migrations = tmp_path / "migrations"
    migrations.mkdir()
    (migrations / "0001_init.sql").write_text(
        "CREATE TABLE IF NOT EXISTS base (id INTEGER PRIMARY KEY);\n", encoding="utf-8"
    )
    (migrations / "incremental.sql").write_text(
        "CREATE TABLE IF NOT EXISTS ping (note TEXT);\nINSERT INTO ping (note) VALUES ('run');\n",
        encoding="utf-8",
    )
    database = Database(tmp_path / "x.db", migrations)

    assert database.initialize() == ["0001_init.sql"]
    assert database.initialize() == []

    with database.session() as conn:
        assert conn.execute("SELECT COUNT(*) FROM ping").fetchone()[0] == 2


def test_missing_migrations_dir_raises(settings: Settings) -> None:
    missing = settings.data_dir / "missing"
    database = Database(settings.data_dir / "x.db", missing)

    with pytest.raises(FileNotFoundError, match="迁移目录不存在"):
        database.initialize()
