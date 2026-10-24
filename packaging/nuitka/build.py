"""构建 Nuitka standalone 发行目录。

用法：python packaging/nuitka/build.py [--skip-web]
产物：build/nuitka/se-manager.dist/
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "build" / "nuitka"
WEB_DIST = REPO_ROOT / "apps" / "web" / "dist"
MIGRATIONS = REPO_ROOT / "apps" / "api" / "migrations"
LAUNCHER = Path(__file__).with_name("launcher.py")
EXE_NAME = "se-manager.exe" if sys.platform == "win32" else "se-manager"
DIST_DIR_NAME = "se-manager.dist"


def run(command: list[str]) -> None:
    print("+", " ".join(command))
    env = os.environ.copy()
    # 默认把 Nuitka 缓存放在仓库 build/ 下：用户目录在受限环境里可能不可写，
    # 也避免把编译缓存散落到安装目录之外难以清理。
    env.setdefault("NUITKA_CACHE_DIR", str(REPO_ROOT / "build" / "nuitka-cache"))
    subprocess.run(command, cwd=REPO_ROOT, check=True, env=env)


def ensure_nuitka() -> None:
    if importlib.util.find_spec("nuitka") is None:
        raise SystemExit(
            "未安装 Nuitka，请先运行: "
            'pip install -e "apps/api[packaging]"（Windows 用 .venv/Scripts/python.exe -m pip）'
        )


def build_web(skip: bool) -> None:
    if skip:
        if not WEB_DIST.is_dir():
            raise SystemExit(f"--skip-web 需要已存在的前端产物: {WEB_DIST}")
        return
    pnpm = "pnpm.cmd" if sys.platform == "win32" else "pnpm"
    run([pnpm, "--dir", "apps/web", "build"])


def nuitka_command() -> list[str]:
    return [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--assume-yes-for-downloads",
        "--remove-output",
        f"--output-dir={OUTPUT_DIR}",
        f"--output-filename={EXE_NAME}",
        f"--include-data-dir={WEB_DIST}=web",
        f"--include-data-dir={MIGRATIONS}=migrations",
        "--include-package=se_manager",
        "--include-package=uvicorn",
        str(LAUNCHER),
    ]


def find_dist_dir() -> Path:
    candidates = sorted(OUTPUT_DIR.glob("*.dist"))
    if not candidates:
        raise SystemExit(f"未找到 Nuitka 产物目录: {OUTPUT_DIR}")
    return candidates[0]


def normalize_dist_dir(dist: Path) -> Path:
    """Nuitka 按主模块名生成 *.dist，这里统一成 se-manager.dist。"""
    target = OUTPUT_DIR / DIST_DIR_NAME
    if dist == target:
        return target
    if target.exists():
        shutil.rmtree(target)
    dist.rename(target)
    return target


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="构建 Nuitka standalone 发行目录")
    parser.add_argument("--skip-web", action="store_true", help="复用已有 apps/web/dist")
    args = parser.parse_args(argv)

    ensure_nuitka()
    build_web(args.skip_web)
    run(nuitka_command())

    dist = normalize_dist_dir(find_dist_dir())
    exe = dist / EXE_NAME
    if not exe.is_file():
        raise SystemExit(f"未找到可执行文件: {exe}")

    print()
    print("产物目录:", dist)
    print("启动命令:", exe)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
