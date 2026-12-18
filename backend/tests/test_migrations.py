from __future__ import annotations

from pathlib import Path

import pytest

from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.core.errors import AppError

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


def test_schema_omits_download_path_and_keeps_config_log_type(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(download_record)")}
        seed_count = conn.execute("SELECT COUNT(*) FROM resource_type").fetchone()[0]
        log_type = conn.execute("SELECT label FROM resource_type WHERE id = 403").fetchone()

    assert "path" not in columns
    assert seed_count > 0
    assert log_type is not None and log_type["label"] == "日志"


def test_seed_has_only_two_download_statuses(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        rows = {
            row["id"]: (row["value"], row["label"])
            for row in conn.execute(
                "SELECT id, value, label FROM resource_type WHERE parent_id = 1"
            )
        }

    assert rows == {
        101: ("undownloaded", "未下载"),
        102: ("downloaded", "已下载"),
    }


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


def test_schema_creates_unique_code_index(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        indexes = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'resource'"
            )
        }

    assert "idx_resource_code_unique" in indexes


def test_duplicate_codes_block_startup(settings: Settings) -> None:
    """存量重复编号拒绝启动，报错里带编号与 id，且不做自动改号（D-04）。"""

    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        conn.execute("DROP INDEX idx_resource_code_unique")
        for title in ("A", "B"):
            conn.execute(
                "INSERT INTO resource (code, title, type_id) VALUES ('COMIC_000001', ?, 201)",
                (title,),
            )
        conn.commit()

    with pytest.raises(AppError) as excinfo:
        database.initialize()

    message = str(excinfo.value)
    assert "重复编号" in message
    assert "COMIC_000001" in message

    with database.session() as conn:
        codes = [row["code"] for row in conn.execute("SELECT code FROM resource ORDER BY id")]

    assert codes == ["COMIC_000001", "COMIC_000001"]


def test_startup_restores_missing_unique_code_index(settings: Settings) -> None:
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        conn.execute("DROP INDEX idx_resource_code_unique")
        conn.commit()

    database.initialize()

    with database.session() as conn:
        indexes = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'resource'"
            )
        }

    assert "idx_resource_code_unique" in indexes
    database = _database(settings)
    database.initialize()

    with database.session() as conn:
        conn.execute("DROP INDEX idx_resource_code_unique")
        for title in ("A", "B"):
            conn.execute(
                "INSERT INTO resource (code, title, type_id) VALUES ('COMIC_000001', ?, 201)",
                (title,),
            )
        conn.commit()

    with pytest.raises(AppError) as excinfo:
        database.initialize()

    message = str(excinfo.value)
    assert "重复编号" in message
    assert "COMIC_000001" in message

    with database.session() as conn:
        codes = [row["code"] for row in conn.execute("SELECT code FROM resource ORDER BY id")]

    assert codes == ["COMIC_000001", "COMIC_000001"]
