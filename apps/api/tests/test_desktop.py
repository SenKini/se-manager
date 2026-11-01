"""桌面入口中与 GUI 无关的部分。"""

from __future__ import annotations

import socket
import sys
import types
import urllib.request
from pathlib import Path

import pytest

from se_manager.core.config import Settings
from se_manager.desktop import (
    dotnet_runtime_config,
    open_window,
    pick_port,
    start_server,
    wait_until_healthy,
)


def unused_url() -> str:
    """借一个刚释放的端口，构造一定连不上的地址。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = int(sock.getsockname()[1])
    return f"http://127.0.0.1:{port}/"


def test_pick_port_returns_local_port() -> None:
    port = pick_port()
    assert 1024 <= port <= 65535


def test_wait_until_healthy_times_out() -> None:
    with pytest.raises(RuntimeError, match="未就绪"):
        wait_until_healthy(unused_url(), timeout=0.5)


def test_start_server_serves_health(settings: Settings, tmp_path: Path) -> None:
    resolved = settings.model_copy(update={"web_dist": tmp_path / "web"})
    handle = start_server(resolved)
    try:
        with urllib.request.urlopen(f"{handle.url}api/health", timeout=5) as response:
            assert response.status == 200
    finally:
        handle.stop()


def test_dotnet_runtime_config_sits_next_to_executable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """onefile 子进程的 .config 必须与子进程 exe 同名同目录，CLR 才会读取。"""
    exe = tmp_path / "se-manager-2.5.0.exe"
    monkeypatch.setattr("se_manager.desktop.process_executable", lambda: exe)

    assert dotnet_runtime_config() == tmp_path / "se-manager-2.5.0.exe.config"


def test_open_window_enables_text_selection_and_downloads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """pywebview 默认禁止选中文本、取消下载；不打开就框选不了，导出也点了没反应。"""
    fake = types.ModuleType("webview")
    calls: dict[str, object] = {}
    settings: dict[str, object] = {"ALLOW_DOWNLOADS": False}

    def create_window(*args: object, **kwargs: object) -> None:
        calls.update(kwargs)

    fake.settings = settings  # type: ignore[attr-defined]
    fake.create_window = create_window  # type: ignore[attr-defined]
    fake.start = lambda: None  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "webview", fake)

    open_window("http://127.0.0.1:1/")

    assert calls["text_select"] is True
    assert settings["ALLOW_DOWNLOADS"] is True
