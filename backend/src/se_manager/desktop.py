"""桌面入口：本地起 HTTP 服务，用系统 WebView 打开前端窗口。

打包产物（PyInstaller onefile 单文件）双击即走这里；开发态用
`python scripts/py.py se_manager.desktop` 预览窗口（先在 `frontend` 下构建前端）。
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import logging
import os
import socket
import sys
import threading
import time
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import uvicorn

from se_manager.app import create_app
from se_manager.core.config import Settings
from se_manager.core.logging import configure_logging
from se_manager.core.paths import dotnet_config_path, executable_dir, is_frozen

WINDOW_TITLE = "se-manager"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 820
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 600
HEALTH_TIMEOUT_SECONDS = 20.0
HEALTH_POLL_SECONDS = 0.1
WINDOW_RUNTIME_HINT = (
    "提示：窗口依赖 .NET/WebView2。单文件版启动窗口前会把随包的 .NET 加载配置注入 CLR，"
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


ATTACH_PARENT_PROCESS = 0xFFFFFFFF


def attach_parent_console() -> bool:
    """把窗口子系统的进程挂到启动它的终端上；没有父控制台时返回 False。

    windowed 构建的进程不自动继承控制台，从 cmd/PowerShell 跑 `--serve` 会看不到输出。
    AttachConsole 只连已存在的控制台、不会新开窗口，所以双击时依旧没有黑框。
    """
    if sys.platform != "win32":
        return False
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return False
    try:
        return bool(windll.kernel32.AttachConsole(ATTACH_PARENT_PROCESS))
    except OSError:
        return False


def console_encoding() -> str:
    """控制台当前代码页对应的编码（中文系统通常是 cp936）。

    窗口子系统下得自己打开 `CONOUT$`；控制台按代码页解释字节，用 UTF-8 往 GBK
    代码页里写会把中文变成乱码，所以先问系统要代码页。
    """
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return "utf-8"
    try:
        codepage = int(windll.kernel32.GetConsoleOutputCP())
    except OSError:
        return "utf-8"
    return f"cp{codepage}" if codepage > 0 else "utf-8"


def ensure_std_streams() -> None:
    """补上缺失的标准流：窗口子系统下 `sys.stdout` / `sys.stderr` 是 None。

    直接 `print()` 或给 logging 装 StreamHandler 都会抛 AttributeError。能挂到终端就写终端，
    否则写空设备——程序不该因为没人接输出而崩掉。
    """
    if sys.stdout is not None and sys.stderr is not None:
        return
    sink: TextIO | None = None
    if attach_parent_console():
        with contextlib.suppress(OSError):
            # 这个流要活到进程结束，不能交给 with 关闭。
            sink = open(  # noqa: SIM115
                "CONOUT$",
                "w",
                encoding=console_encoding(),
                errors="replace",
                buffering=1,
            )
    if sink is None:
        sink = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    if sys.stdout is None:
        sys.stdout = sink
    if sys.stderr is None:
        sys.stderr = sink


def configure_dotnet() -> Path | None:
    """把随包解压的 .NET 配置交给 CLR，让中文路径下的程序集能加载。

    必须在 `import webview`（进而 import clr）之前调用：.NET 运行时在 clr 首次导入时
    才初始化，AppDomain 的配置只能在那之前指定。
    """
    if sys.platform != "win32":
        return None
    config = dotnet_config_path()
    if config is None:
        return None
    try:
        import pythonnet

        pythonnet.set_runtime("netfx", config_file=str(config))
    except Exception:  # 缺 pythonnet 或 netfx 不可用：退回 CLR 默认配置
        logger.warning("无法应用 .NET 加载配置 %s，中文路径下窗口可能打不开", config, exc_info=True)
        return None
    return config


def open_window(url: str) -> None:
    """打开桌面窗口，阻塞到窗口关闭。"""
    configure_dotnet()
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


def report_error(message: str) -> None:
    """打包后没有控制台，用系统弹窗兜底。"""
    logger.error(message)
    windll = getattr(ctypes, "windll", None)
    if windll is not None:
        windll.user32.MessageBoxW(None, message, WINDOW_TITLE, 0x10)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    ensure_std_streams()
    try:
        settings = Settings()
    except Exception as exc:  # 配置问题也要弹窗，否则无控制台时静默退出
        report_error(f"读取配置失败：{exc}")
        return 1

    configure_logging(settings.log_level)

    runtime_config = dotnet_config_path()
    logger.info(
        "启动：executable=%s frozen=%s exe_dir=%s data_dir=%s dotnet_config=%s",
        sys.executable,
        is_frozen(),
        executable_dir(),
        settings.data_dir,
        runtime_config,
    )
    if is_frozen() and sys.platform == "win32" and runtime_config is None:
        logger.warning("缺少随包的 .NET 加载配置，中文路径下窗口可能打不开")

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
