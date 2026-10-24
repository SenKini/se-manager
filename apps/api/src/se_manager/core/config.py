"""运行配置。环境变量前缀 SE_MANAGER_，也可用 .env 覆盖。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from se_manager.core.paths import (
    default_data_dir,
    default_migrations_dir,
    default_web_dist,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SE_MANAGER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "127.0.0.1"
    port: int = Field(default=8765, ge=1024, le=65535)
    log_level: str = "INFO"
    data_dir: Path = Field(default_factory=default_data_dir)
    web_dist: Path = Field(default_factory=default_web_dist)
    migrations_dir: Path = Field(default_factory=default_migrations_dir)

    @property
    def database_path(self) -> Path:
        return self.data_dir / "se-manager.db"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
