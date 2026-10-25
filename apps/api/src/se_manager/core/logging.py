"""日志初始化：输出到控制台（有控制台时），业务日志另有数据库记录。"""

from __future__ import annotations

import logging
import sys


def configure_logging(level: str) -> None:
    """配置根日志；无控制台（打包后的窗口形态）时只保留内存日志。"""
    handlers: list[logging.Handler] = []
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        handlers=handlers or [logging.NullHandler()],
        force=True,
    )
