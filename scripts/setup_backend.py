"""用本机 Python 把后端依赖装到项目内 .pysite，不创建虚拟环境。

依赖清单唯一来源是 backend/pyproject.toml；运行本脚本的 Python 就是之后
运行项目所用的解释器，装出来的包只落在仓库里，不写进系统 site-packages。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND = REPO_ROOT / "backend"
SITE_DIR = REPO_ROOT / ".pysite"


def requirements() -> list[str]:
    """读 pyproject 的 dependencies 与全部 optional-dependencies，去重保序。"""
    data = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    items = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        items.extend(group)
    return list(dict.fromkeys(items))


def run(command: list[str]) -> None:
    print("+ " + " ".join(command))
    env = {**os.environ, "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_NO_INPUT": "1"}
    result = subprocess.run(command, cwd=REPO_ROOT, stdin=subprocess.DEVNULL, check=False, env=env)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--target",
            str(SITE_DIR),
            "--upgrade",
            *requirements(),
        ]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
