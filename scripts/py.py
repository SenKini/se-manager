"""用本机 Python 运行模块，同时加载项目内 .pysite 依赖与后端源码。

用法：python scripts/py.py <模块名|脚本路径> [参数...]
等价于「python -m 模块名」，但解释器始终是运行本脚本的本机 Python，
第三方包来自仓库内的 .pysite，不依赖虚拟环境或系统 site-packages。
"""

from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = REPO_ROOT / ".pysite"
BACKEND_SRC = REPO_ROOT / "backend" / "src"


def project_paths() -> list[str]:
    return [str(SITE_DIR), str(BACKEND_SRC)]


def main() -> int:
    if len(sys.argv) < 2:
        raise SystemExit("用法: python scripts/py.py <模块名|脚本路径> [参数...]")

    target, *args = sys.argv[1:]
    paths = project_paths()
    sys.path[:0] = paths
    # build.py 会再起一个本机 Python 跑 PyInstaller，子进程也要能看到这些路径。
    os.environ["PYTHONPATH"] = os.pathsep.join(
        [*paths, os.environ.get("PYTHONPATH", "")]
    ).rstrip(os.pathsep)

    script = Path(target)
    sys.argv = [target, *args]
    if script.suffix == ".py" and script.is_file():
        runpy.run_path(str(script.resolve()), run_name="__main__")
    else:
        runpy.run_module(target, run_name="__main__", alter_sys=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
