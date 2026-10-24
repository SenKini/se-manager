from __future__ import annotations

from pathlib import Path

import pytest

from se_manager.core.config import Settings

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", migrations_dir=MIGRATIONS_DIR)
