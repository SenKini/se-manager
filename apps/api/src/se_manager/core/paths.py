"""运行路径解析。

开发态从仓库布局推导；Nuitka 编译态（standalone）以可执行文件所在目录为根，
前端产物与迁移脚本由打包脚本复制到该目录。
"""

from __future__ import annotations

import sys
from pathlib import Path

import platformdirs

APP_NAME = "se-manager"
APP_AUTHOR = "se-manager"


def is_frozen() -> bool:
    """是否为 Nuitka 编译产物。"""
    return "__compiled__" in globals()


def bundle_root() -> Path:
    """编译态返回可执行文件目录；开发态返回仓库根目录。"""
    if is_frozen():
        return Path(sys.argv[0]).resolve().parent
    return Path(__file__).resolve().parents[5]


def default_web_dist() -> Path:
    return bundle_root() / "web" if is_frozen() else bundle_root() / "apps" / "web" / "dist"


def default_migrations_dir() -> Path:
    return (
        bundle_root() / "migrations"
        if is_frozen()
        else bundle_root() / "apps" / "api" / "migrations"
    )


def default_data_dir() -> Path:
    """用户数据目录（不写进安装目录）。"""
    return Path(platformdirs.user_data_dir(APP_NAME, APP_AUTHOR))
