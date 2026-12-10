"""创建 backend/.venv 并以可编辑模式安装后端（含 dev 依赖）。

全程用 Python 自己跑 pip，不经过任何包管理器包装层。装在 backend 下，
前后端各有一套依赖与启动方式。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND = REPO_ROOT / "backend"
IS_WINDOWS = sys.platform == "win32"
VENV_DIR = BACKEND / ".venv"
VENV_PYTHON = (
    VENV_DIR / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
)


def base_python() -> str:
    """建 venv 用的解释器；本机装了多个版本时可用 SE_PYTHON 指定。"""
    return os.environ.get("SE_PYTHON") or sys.executable


def run(command: list[str]) -> None:
    print("+ " + " ".join(command))
    env = {**os.environ, "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_NO_INPUT": "1"}
    result = subprocess.run(
        command,
        cwd=BACKEND,
        stdin=subprocess.DEVNULL,
        check=False,
        env=env,
    )
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    if not VENV_PYTHON.exists():
        run([base_python(), "-m", "venv", str(VENV_DIR)])
    run([str(VENV_PYTHON), "-m", "pip", "install", "--upgrade", "pip"])
    # 先装构建后端，再用 --no-build-isolation 做可编辑安装：pip 的隔离构建环境
    # 在某些受限沙箱/公司网络下会卡住，而 hatchling 本身很轻量。
    run([str(VENV_PYTHON), "-m", "pip", "install", "hatchling>=1.26", "editables"])
    run(
        [
            str(VENV_PYTHON),
            "-m",
            "pip",
            "install",
            "--no-build-isolation",
            "-e",
            ".[dev]",
            "--no-input",
        ]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
