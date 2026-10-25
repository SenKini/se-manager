"""运行路径解析。

开发态从仓库布局推导；Nuitka 编译态（onefile 解包目录或 standalone 目录）以
编译模块自身的位置推导根目录，前端产物与迁移脚本由打包脚本放在该目录下。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 开发态数据落仓库内（build/ 已在 .gitignore），不写系统用户目录：
# 受限环境（沙箱、只读 %APPDATA%）下也能直接跑起来。
DEV_DATA_DIRNAME = "build/data"


def is_frozen() -> bool:
    """是否为 Nuitka 编译产物。"""
    return "__compiled__" in globals()


def bundle_root() -> Path:
    """编译态返回打包根目录；开发态返回仓库根目录。"""
    if not is_frozen():
        return Path(__file__).resolve().parents[5]
    compiled_root = Path(__file__).resolve().parents[2]
    # 编译模块位于 <解包目录>/se_manager/core/paths.pyd，数据目录在解包根下。
    if (compiled_root / "web").is_dir() or (compiled_root / "migrations").is_dir():
        return compiled_root
    # 兜底：standalone 形态下数据目录也可与可执行文件同级。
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
    """可执行文件所在目录（onefile 下即 exe 自身所在目录，不是解包临时目录）。"""
    return Path(sys.executable).resolve().parent


def default_data_dir() -> Path:
    """数据目录：编译态与 exe 同目录（便携形态），开发态为仓库内 `build/data`。"""
    if is_frozen():
        return executable_dir()
    return bundle_root() / DEV_DATA_DIRNAME
