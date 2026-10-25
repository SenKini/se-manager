"""归档需要的目录上下文：取主目录或给出可读的错误。"""

from __future__ import annotations

from pathlib import Path

from se_manager.core.db import Database
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.config.application import queries as config_queries


def require_main_dir(database: Database, type_id: int, label: str, action: str) -> Path:
    with database.session() as conn:
        try:
            directory = config_queries.main_dir(conn, type_id)
        except Exception as error:
            raise ArchiveInvalidError(
                f"{action}：还没有设置{label}主目录，请先到目录配置里指定"
            ) from error
    return Path(str(directory["path"]))
