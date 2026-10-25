"""运行路径解析。

开发态从仓库布局推导；Nuitka 编译态（onefile 解包目录或 standalone 目录）以
编译模块自身的位置推导根目录，前端产物与迁移脚本由打包脚本放在该目录下。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Nuitka onefile 会把程序解包到临时目录再起子进程，父进程（真正被双击的 exe）PID 放在这里。
ONEFILE_PARENT_ENV = "NUITKA_ONEFILE_PARENT"
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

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


def _process_image_path(pid: int) -> Path | None:
    """用 Win32 API 取指定进程的可执行文件路径。"""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        size = ctypes.c_uint32(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return Path(buffer.value).resolve()
    finally:
        kernel32.CloseHandle(handle)


def onefile_parent_dir() -> Path | None:
    """onefile 形态下返回「真正被双击的 exe」所在目录。

    onefile 子进程里的 sys.executable 指向解包目录中的 launcher，直接用它会把数据目录
    落到 %TEMP% 的缓存里（移动 exe 后就「读不到同目录的 db」），所以先向父进程问路径。
    """
    raw = os.environ.get(ONEFILE_PARENT_ENV)
    if not raw or sys.platform != "win32":
        return None
    try:
        pid = int(raw)
    except ValueError:
        return None
    image = _process_image_path(pid)
    return image.parent if image is not None else None


def executable_dir() -> Path:
    """可执行文件所在目录（onefile 下即 exe 自身所在目录，不是解包临时目录）。"""
    parent_dir = onefile_parent_dir()
    if parent_dir is not None:
        return parent_dir
    return Path(sys.executable).resolve().parent


def default_data_dir() -> Path:
    """数据目录：编译态与 exe 同目录（便携形态），开发态为仓库内 `build/data`。"""
    if is_frozen():
        return executable_dir()
    return bundle_root() / DEV_DATA_DIRNAME
