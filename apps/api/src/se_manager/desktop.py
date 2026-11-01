"""桌面入口：本地起 HTTP 服务，用系统 WebView 打开前端窗口。

打包产物（Nuitka onefile 单文件）双击即走这里；开发态用
`python -m se_manager.desktop` 预览窗口（先 `pnpm build:web`）。
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import logging
import socket
import sys
import threading
import time
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import uvicorn

from se_manager.app import create_app
from se_manager.core.config import Settings
from se_manager.core.logging import configure_logging
from se_manager.core.paths import executable_dir, is_frozen, process_executable

WINDOW_TITLE = "se-manager"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 820
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 600
HEALTH_TIMEOUT_SECONDS = 20.0
HEALTH_POLL_SECONDS = 0.1
WINDOW_RUNTIME_HINT = (
    "提示：窗口依赖 .NET/WebView2。单文件版已内置 .NET 加载配置（随 exe 解压的 <exe>.config），"
    "中文路径可直接运行；若仍出现该错误，请确认 exe 完整、WebView2 运行时已安装，"
    "并把程序放在可写的本地目录（不要放只读盘或网络盘）。"
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ServerHandle:
    """后台 HTTP 服务句柄。"""

    server: uvicorn.Server
    thread: threading.Thread
    url: str

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=5)


def pick_port() -> int:
    """挑一个空闲的本地端口。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_until_healthy(url: str, timeout: float = HEALTH_TIMEOUT_SECONDS) -> None:
    """轮询 /api/health，直到服务可用或超时。"""
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}api/health", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError as exc:  # URLError 是 OSError 的子类
            last_error = exc
        time.sleep(HEALTH_POLL_SECONDS)
    raise RuntimeError(f"后端在 {timeout:g} 秒内未就绪: {url}") from last_error


def start_server(settings: Settings, port: int | None = None) -> ServerHandle:
    """在后台线程启动 HTTP 服务，返回以 / 结尾的访问地址。

    port 为 None 时自动挑空闲端口（窗口模式），--serve 调试用配置端口。
    """
    bound_port = port if port is not None else pick_port()
    config = uvicorn.Config(
        create_app(settings, setup_logging=False),
        host=settings.host,
        port=bound_port,
        log_config=None,
        access_log=False,
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="se-manager-http", daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{bound_port}/"
    wait_until_healthy(url)
    logger.info("HTTP 服务已就绪: %s", url)
    return ServerHandle(server, thread, url)


def open_window(url: str) -> None:
    """打开桌面窗口，阻塞到窗口关闭。"""
    import webview  # 仅桌面形态需要；CI 与测试环境不安装

    # pywebview 默认取消页面发起的下载：导出 xlsx 时点了没反应就是这里拦掉的。
    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.create_window(
        WINDOW_TITLE,
        url,
        width=WINDOW_WIDTH,
        height=WINDOW_HEIGHT,
        min_size=(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT),
        # pywebview 默认禁止选择文本；列表里的编号、路径、标题要能用鼠标框选复制。
        text_select=True,
    )
    webview.start()


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="se-manager", description="SE Manager 桌面应用")
    parser.add_argument(
        "--serve",
        action="store_true",
        help="只启动后台服务并打印地址，不打开窗口（调试用）",
    )
    return parser.parse_args(argv)


def explain_error(exc: BaseException) -> str:
    """给已知的环境类失败补一句可操作的提示。"""
    text = str(exc)
    if "0x80131515" in text or "Python.Runtime.Loader" in text or "file:///" in text:
        return f"{text}\n\n{WINDOW_RUNTIME_HINT}"
    return text


def dotnet_runtime_config() -> Path:
    """onefile 子进程的 .NET 配置文件（打包时随 payload 解压到进程 exe 同级）。"""
    executable = process_executable()
    return executable.with_name(executable.name + ".config")


def report_error(message: str) -> None:
    """打包后没有控制台，用系统弹窗兜底。"""
    logger.error(message)
    windll = getattr(ctypes, "windll", None)
    if windll is not None:
        windll.user32.MessageBoxW(None, message, WINDOW_TITLE, 0x10)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        settings = Settings()
    except Exception as exc:  # 配置问题也要弹窗，否则无控制台时静默退出
        report_error(f"读取配置失败：{exc}")
        return 1

    configure_logging(settings.log_level)

    runtime_config = dotnet_runtime_config()
    logger.info(
        "启动：executable=%s frozen=%s exe_dir=%s data_dir=%s dotnet_config=%s",
        sys.executable,
        is_frozen(),
        executable_dir(),
        settings.data_dir,
        runtime_config,
    )
    if is_frozen() and sys.platform == "win32" and not runtime_config.is_file():
        logger.warning("缺少 .NET 加载配置 %s，中文路径下窗口可能打不开", runtime_config)

    try:
        handle = start_server(settings, settings.port if args.serve else None)
    except Exception as exc:
        logger.exception("后端启动失败")
        report_error(f"启动失败：{exc}")
        return 1

    try:
        if args.serve:
            print(f"后端已启动: {handle.url}（Ctrl+C 退出）", flush=True)
            with contextlib.suppress(KeyboardInterrupt):
                handle.thread.join()
        else:
            open_window(handle.url)
    except Exception as exc:
        logger.exception("窗口启动失败")
        report_error(f"窗口启动失败：{explain_error(exc)}")
        return 1
    finally:
        handle.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
