"""后端开发服务器：在配置端口起 uvicorn 并热重载。

前端另有自己的启动方式（`frontend` 下 `pnpm dev`），Vite 把 `/api` 代理到这里。
"""

from __future__ import annotations

import argparse
import socket
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from se_manager.core.config import Settings

APP_IMPORT = "se_manager.app:create_app"
# 只监听源码目录，启动目录是仓库根还是 backend 都能正常热重载。
SOURCE_DIR = Path(__file__).resolve().parents[1]


def port_available(host: str, port: int) -> bool:
    """端口能否绑定（不监听，只试一下）。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, port))
        except OSError:
            return False
    return True


def occupied_hint(port: int) -> str:
    """端口被占用时给一句可操作的提示：多半是上次的 uvicorn 没退。"""
    lines = [
        f"端口 {port} 已被占用，后端没有启动。",
        "多半是上一次的 uvicorn 还在跑：热重载不会挂载新增路由，",
        "复用旧进程会看到 Method Not Allowed、模板下载成 .htm 之类的假故障。",
    ]
    if sys.platform == "win32":
        lines += [
            f"查占用：Get-NetTCPConnection -LocalPort {port} -State Listen",
            "杀掉：taskkill /PID <pid> /T /F（必须杀进程树，否则子进程仍占端口）",
        ]
    else:
        lines += [f"查占用：ss -ltnp | grep {port}", "杀掉：kill -9 <pid>"]
    return "\n".join(lines)


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="se-manager-devserver",
        description="后端开发服务器（uvicorn 热重载，默认 127.0.0.1:8765）",
    )
    parser.add_argument("--host", default=None, help="监听地址，默认取 SE_MANAGER_HOST")
    parser.add_argument("--port", type=int, default=None, help="监听端口，默认取 SE_MANAGER_PORT")
    parser.add_argument("--no-reload", action="store_true", help="关闭热重载")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    settings = Settings()
    host = args.host or settings.host
    port = args.port or settings.port

    if not port_available(host, port):
        print(occupied_hint(port), file=sys.stderr)
        return 1

    uvicorn.run(
        APP_IMPORT,
        factory=True,
        host=host,
        port=port,
        reload=not args.no_reload,
        reload_dirs=[str(SOURCE_DIR)],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
