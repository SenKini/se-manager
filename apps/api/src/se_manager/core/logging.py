"""日志初始化。"""

from __future__ import annotations

import logging
import sys
from pathlib import Path


def configure_logging(level: str, log_file: Path | None = None) -> None:
    """配置根日志。

    log_file 用于打包后没有控制台的场景（冻结态默认写用户数据目录）。
    """
    handlers: list[logging.Handler] = []
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        handlers=handlers or [logging.NullHandler()],
        force=True,
    )
