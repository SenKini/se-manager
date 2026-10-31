"""运行路径解析。

开发态从仓库布局推导；Nuitka 编译态以编译模块自身位置推导打包根目录，
前端产物与迁移脚本位于该根目录下。onefile 形态下编译模块与 `sys.executable`
都在 %TEMP% 的解包目录里，数据目录必须取外层 exe 所在目录
（`__compiled__.containing_dir`），否则数据库会落到随时可被清掉的解包缓存中。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# 开发态数据落仓库内（build/ 已在 .gitignore），不写系统用户目录：
# 受限环境（沙箱、只读 %APPDATA%）下也能直接跑起来。
DEV_DATA_DIRNAME = "build/data"


def is_frozen() -> bool:
    """是否为 Nuitka 编译产物。"""
    return "__compiled__" in globals()


def _compiled_attr(name: str) -> Any:
    """读 Nuitka 注入的 `__compiled__` 字段；开发态返回 None。"""
    compiled = globals().get("__compiled__")
    return getattr(compiled, name, None) if compiled is not None else None


def _compiled_path(name: str) -> Path | None:
    value = _compiled_attr(name)
    return Path(value) if isinstance(value, str) and value else None


def bundle_root() -> Path:
    """编译态返回打包（onefile 解包）根目录；开发态返回仓库根目录。"""
    if not is_frozen():
        return Path(__file__).resolve().parents[5]
    compiled_root = Path(__file__).resolve().parents[2]
    # 编译模块位于 <打包根>/se_manager/core/paths，web/ 与 migrations/ 在根下。
    if (compiled_root / "web").is_dir() or (compiled_root / "migrations").is_dir():
        return compiled_root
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

    onefile 形态下 `sys.executable` 指向 %TEMP% 里的解包副本，只有
    `__compiled__.containing_dir`（Nuitka 记录的原始 exe 目录）才是用户放程序的位置；
    开发态直接取当前解释器目录。
    """
    containing = _compiled_path("containing_dir")
    if containing is not None:
        return containing.resolve()
    original = _compiled_path("original_argv0")
    if original is not None:
        return original.resolve().parent
    return Path(sys.executable).resolve().parent


def process_executable() -> Path:
    """当前进程的可执行文件。

    onefile 子进程的 `sys.executable` 是解包目录里的 python.exe（Nuitka 在 standalone 模式下的约定），
    真正的进程镜像是 `__compiled__.process_exe`（解包目录里的 <版本号>.exe）。
    打包时随 payload 解压的 `<exe>.config` 必须与它同名同目录才会被 CLR 读取。
    """
    compiled_exe = _compiled_path("process_exe")
    if compiled_exe is not None:
        return compiled_exe.resolve()
    return Path(sys.executable).resolve()


def default_data_dir() -> Path:
    """数据目录：编译态与外层 exe 同目录（数据随 exe 走），开发态为仓库内 `build/data`。"""
    if is_frozen():
        return executable_dir()
    return bundle_root() / DEV_DATA_DIRNAME
