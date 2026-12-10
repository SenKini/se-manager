"""运行路径解析。

开发态从仓库布局推导；PyInstaller onefile 冻结态把前端产物、迁移脚本与 .NET 配置
解压到 `sys._MEIPASS`，而数据目录必须跟着外层 exe（`sys.executable` 所在目录），
否则数据库会落到随时会被清掉的临时解包目录里。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 开发态数据落仓库内（build/ 已在 .gitignore），不写系统用户目录：
# 受限环境（沙箱、只读 %APPDATA%）下也能直接跑起来。
DEV_DATA_DIRNAME = "build/data"

# 打包时随 payload 解压的 .NET 加载配置（见 packaging/pyinstaller/windows-app.config）。
DOTNET_CONFIG_NAME = "windows-app.config"


def is_frozen() -> bool:
    """是否为 PyInstaller 打包产物。"""
    return bool(getattr(sys, "frozen", False))


def bundle_root() -> Path:
    """冻结态返回 payload 解包目录（`sys._MEIPASS`）；开发态返回仓库根目录。"""
    if not is_frozen():
        return Path(__file__).resolve().parents[5]
    meipass = getattr(sys, "_MEIPASS", None)
    if isinstance(meipass, str) and meipass:
        return Path(meipass)
    return Path(sys.executable).resolve().parent


def default_web_dist() -> Path:
    return bundle_root() / "web" if is_frozen() else bundle_root() / "apps" / "web" / "dist"


def default_migrations_dir() -> Path:
    return (
        bundle_root() / "migrations"
        if is_frozen()
        else bundle_root() / "apps" / "api" / "migrations"
    )


def executable_dir() -> Path:
    """外层可执行文件所在目录。

    onefile 下 `sys._MEIPASS` 才是解包目录，`sys.executable` 始终指向用户放在磁盘上的
    exe，因此数据目录取它的父目录；开发态即当前解释器目录。
    """
    return Path(sys.executable).resolve().parent


def dotnet_config_path() -> Path | None:
    """随包解压的 .NET 加载配置；开发态没有（也不需要）。"""
    if not is_frozen():
        return None
    candidate = bundle_root() / DOTNET_CONFIG_NAME
    return candidate if candidate.is_file() else None


def default_data_dir() -> Path:
    """数据目录：冻结态与外层 exe 同目录（数据随 exe 走），开发态为仓库内 `build/data`。"""
    if is_frozen():
        return executable_dir()
    return bundle_root() / DEV_DATA_DIRNAME
