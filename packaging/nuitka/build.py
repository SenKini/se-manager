"""构建 Nuitka onefile 桌面程序。

用法：python packaging/nuitka/build.py [--skip-web]
产物：build/nuitka/se-manager-<version>.exe（单文件，内含前端产物与迁移脚本）
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "build" / "nuitka"
WEB_DIST = REPO_ROOT / "apps" / "web" / "dist"
MIGRATIONS = REPO_ROOT / "apps" / "api" / "migrations"
LAUNCHER = Path(__file__).with_name("launcher.py")
ICON = REPO_ROOT / "packaging" / "icons" / "se-manager.ico"
VERSION_FILE = REPO_ROOT / "apps" / "api" / "src" / "se_manager" / "version.py"


def app_version() -> str:
    """从 version.py 读版本号，补成 Nuitka 要求的四段格式。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    parts = ([*match.group(1).split("."), "0", "0", "0", "0"])[:4]
    return ".".join(parts)


def app_version_triple() -> str:
    """从 version.py 读版本号，取前三段（如 2.2.0），用于 exe 文件名。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    return ".".join(match.group(1).split(".")[:3])


EXE_NAME = (
    ("se-manager-" + app_version_triple() + ".exe")
    if sys.platform == "win32"
    else ("se-manager-" + app_version_triple())
)
LEGACY_DIST_DIR = OUTPUT_DIR / "se-manager.dist"
BUILD_TMP = REPO_ROOT / "build" / "tmp" / "nuitka"

# onefile 默认每次启动都解包到 %TEMP% 的随机目录，启动要几秒。
# cached 模式把解包结果固定到 {TEMP}/se-manager/{VERSION}，第二次启动只做 CRC 校验、
# 不再解压写盘；目录里的 {VERSION} 由 --file-version/--product-version 提供。
ONEFILE_CACHE_SPEC = "{TEMP}/se-manager/{VERSION}"

# pywebview 由 Nuitka 内置插件（始终启用）负责，包含 WebView2 加载器等数据文件；
# pythonnet 与 clr_loader 是动态加载的 .NET 桥，需显式纳入。
DOTNET_PACKAGES = ("pythonnet", "clr_loader")


def run(command: list[str]) -> None:
    print("+", " ".join(command))
    env = os.environ.copy()
    # 默认把 Nuitka 缓存放在仓库 build/ 下：用户目录在受限环境里可能不可写，
    # 也避免把编译缓存散落到安装目录之外难以清理。
    env.setdefault("NUITKA_CACHE_DIR", str(REPO_ROOT / "build" / "nuitka-cache"))
    # 链接器会把 .tmp 中间文件写进 %TEMP%；受限环境（沙箱、无写权限、被清理）里
    # link.exe 会直接报 LNK1104 无法打开 lnk{...}.tmp，导致 Scons 后端以 Error 1104 退出。
    # 统一把 TMP/TEMP 指到仓库内的 build/tmp/nuitka，构建过程不依赖用户临时目录。
    BUILD_TMP.mkdir(parents=True, exist_ok=True)
    env["TMP"] = str(BUILD_TMP)
    env["TEMP"] = str(BUILD_TMP)
    subprocess.run(command, cwd=REPO_ROOT, check=True, env=env)


def ensure_nuitka() -> None:
    if importlib.util.find_spec("nuitka") is None:
        raise SystemExit(
            "未安装 Nuitka，请先运行: "
            'pip install -e "apps/api[packaging]"（Windows 用 .venv/Scripts/python.exe -m pip）'
        )


def ensure_icon() -> None:
    """exe 图标缺失时 Nuitka 会静默退回默认图标，提前报错更好排查。"""
    if sys.platform == "win32" and not ICON.is_file():
        raise SystemExit(
            f"缺少图标文件: {ICON}\n请运行 python packaging/icons/make_icons.py 重新生成"
        )


def build_web(skip: bool) -> None:
    if skip:
        if not WEB_DIST.is_dir():
            raise SystemExit(f"--skip-web 需要已存在的前端产物: {WEB_DIST}")
        return
    pnpm = "pnpm.cmd" if sys.platform == "win32" else "pnpm"
    run([pnpm, "--dir", "apps/web", "build"])


def nuitka_command() -> list[str]:
    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--onefile",
        "--assume-yes-for-downloads",
        "--remove-output",
        f"--output-dir={OUTPUT_DIR}",
        f"--output-filename={EXE_NAME}",
        f"--include-data-dir={WEB_DIST}=web",
        f"--include-data-dir={MIGRATIONS}=migrations",
        "--include-package=se_manager",
        "--include-package=uvicorn",
        "--onefile-cache-mode=cached",
        f"--onefile-tempdir-spec={ONEFILE_CACHE_SPEC}",
        f"--product-version={app_version()}",
        f"--file-version={app_version()}",
    ]
    command += [f"--include-package={name}" for name in DOTNET_PACKAGES]
    if sys.platform == "win32":
        command.append("--windows-console-mode=disable")
        command.append(f"--windows-icon-from-ico={ICON}")
    command.append(str(LAUNCHER))
    return command


def cleanup_legacy() -> None:
    """清掉旧版 standalone 目录与上次中断留下的中间产物。"""
    stale = [LEGACY_DIST_DIR]
    stale += [
        OUTPUT_DIR / f"{LAUNCHER.stem}{suffix}" for suffix in (".build", ".dist", ".onefile-build")
    ]
    for path in stale:
        if path.is_dir():
            shutil.rmtree(path)


def ensure_exe_replaceable() -> None:
    """运行中的旧 exe 会锁住文件，提前给出可操作的提示。"""
    exe = OUTPUT_DIR / EXE_NAME
    if not exe.exists():
        return
    try:
        exe.unlink()
    except PermissionError:
        raise SystemExit(
            f"旧产物被占用，无法覆盖: {exe}\n"
            "请先关闭正在运行的 se-manager 窗口"
            f"（或执行 taskkill /IM {EXE_NAME} /T /F）后重新构建。"
        ) from None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="构建 Nuitka onefile 桌面程序")
    parser.add_argument("--skip-web", action="store_true", help="复用已有 apps/web/dist")
    args = parser.parse_args(argv)

    ensure_nuitka()
    ensure_icon()
    build_web(args.skip_web)
    cleanup_legacy()
    ensure_exe_replaceable()
    run(nuitka_command())

    exe = OUTPUT_DIR / EXE_NAME
    if not exe.is_file():
        raise SystemExit(f"未找到可执行文件: {exe}")

    size_mb = exe.stat().st_size / (1024 * 1024)
    print()
    print(f"产物: {exe}（{size_mb:.1f} MB）")
    print("运行: 双击该文件；命令行加 --serve 可只启动服务用于调试")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
