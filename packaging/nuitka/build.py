"""构建 Nuitka standalone 便携版。

用法：python packaging/nuitka/build.py [--skip-web]
产物：build/nuitka/se-manager-<版本号>/（整个目录可拷贝）与同名 zip。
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
BUILD_TMP = REPO_ROOT / "build" / "tmp" / "nuitka"

# pywebview 由 Nuitka 内置插件（始终启用）负责，包含 WebView2 加载器等数据文件；
# pythonnet 与 clr_loader 是动态加载的 .NET 桥，需显式纳入。
DOTNET_PACKAGES = ("pythonnet", "clr_loader")


def app_version() -> str:
    """从 version.py 读版本号，补成 Nuitka 要求的四段格式。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    parts = ([*match.group(1).split("."), "0", "0", "0", "0"])[:4]
    return ".".join(parts)


def app_version_triple() -> str:
    """从 version.py 读版本号，取前三段（如 2.3.0），用于目录和 exe 文件名。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    return ".".join(match.group(1).split(".")[:3])


DIST_NAME = "se-manager-" + app_version_triple()
EXE_NAME = DIST_NAME + ".exe"
DIST_DIR = OUTPUT_DIR / DIST_NAME
ZIP_PATH = OUTPUT_DIR / f"{DIST_NAME}-portable.zip"

# 旧 onefile / 旧 standalone 产物：构建前清掉，避免把过期文件混进新目录。
LEGACY_ARTIFACTS = (
    OUTPUT_DIR / "se-manager.dist",
    OUTPUT_DIR / "launcher.dist",
    OUTPUT_DIR / "launcher.build",
    OUTPUT_DIR / "launcher.onefile-build",
    OUTPUT_DIR / f"{DIST_NAME}.exe",
)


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
    """standalone 命令：产物是目录，exe 与 web/、migrations/、运行库同级。"""
    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--mode=standalone",
        "--assume-yes-for-downloads",
        "--remove-output",
        f"--output-dir={OUTPUT_DIR}",
        f"--output-filename={EXE_NAME}",
        f"--output-folder-name={DIST_NAME}",
        f"--include-data-dir={WEB_DIST}=web",
        f"--include-data-dir={MIGRATIONS}=migrations",
        "--include-package=se_manager",
        "--include-package=uvicorn",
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
    """清掉旧的 onefile 产物与上次中断留下的中间目录。"""
    for path in LEGACY_ARTIFACTS:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.is_file():
            path.unlink(missing_ok=True)


def prepare_output() -> None:
    """删除上一次的便携目录；被运行中的 exe 占用时给出可操作提示。"""
    try:
        cleanup_legacy()
    except OSError as exc:
        raise SystemExit(
            f"旧产物被占用，无法清理: {exc}\n请先关闭正在运行的程序后重新构建。"
        ) from exc
    if not DIST_DIR.exists():
        return
    try:
        shutil.rmtree(DIST_DIR)
    except OSError as exc:
        raise SystemExit(
            f"旧便携目录被占用，无法覆盖: {DIST_DIR}\n"
            f"请先关闭正在运行的程序（或执行 taskkill /IM {EXE_NAME} /T /F）后重新构建。"
        ) from exc


def make_zip() -> Path:
    """把便携目录打成同名 zip，方便整体分发。"""
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    shutil.make_archive(
        str(ZIP_PATH.with_suffix("")),
        "zip",
        root_dir=OUTPUT_DIR,
        base_dir=DIST_NAME,
    )
    return ZIP_PATH


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="构建 se-manager 便携版")
    parser.add_argument("--skip-web", action="store_true", help="复用已有 apps/web/dist")
    args = parser.parse_args(argv)

    ensure_nuitka()
    ensure_icon()
    build_web(args.skip_web)
    prepare_output()
    run(nuitka_command())

    exe = DIST_DIR / EXE_NAME
    if not exe.is_file():
        raise SystemExit(f"未找到可执行文件: {exe}")
    archive = make_zip()
    folder_mb = sum(path.stat().st_size for path in DIST_DIR.rglob("*") if path.is_file()) / (
        1024 * 1024
    )

    print()
    print(f"便携目录: {DIST_DIR}（{folder_mb:.1f} MB）")
    print(f"分发压缩包: {archive}")
    print(f"运行: 双击 {exe}；整个目录可拷贝到其它位置，数据写在 exe 同目录")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
