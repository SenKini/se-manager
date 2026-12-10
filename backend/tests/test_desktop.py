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
    configure_dotnet,
    console_encoding,
    ensure_std_streams,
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


def test_configure_dotnet_hands_bundled_config_to_clr(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """中文路径靠随包的 windows-app.config 当 AppDomain 配置，必须在 import webview 之前注入。"""
    config = tmp_path / "windows-app.config"
    config.write_text("<configuration />", encoding="utf-8")
    calls: list[tuple[str, dict[str, str]]] = []

    fake = types.ModuleType("pythonnet")
    fake.set_runtime = lambda runtime, **params: calls.append((runtime, params))  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pythonnet", fake)
    monkeypatch.setattr("se_manager.desktop.dotnet_config_path", lambda: config)

    assert configure_dotnet() == config
    assert calls == [("netfx", {"config_file": str(config)})]


def test_configure_dotnet_without_config_is_noop(monkeypatch: pytest.MonkeyPatch) -> None:
    """开发态没有随包配置，保持 CLR 默认配置即可。"""
    monkeypatch.setattr("se_manager.desktop.dotnet_config_path", lambda: None)

    assert configure_dotnet() is None


def test_console_encoding_follows_windows_code_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """往 GBK 代码页的控制台写 UTF-8 会乱码，得按代码页选编码。"""
    fake = types.SimpleNamespace(
        windll=types.SimpleNamespace(kernel32=types.SimpleNamespace(GetConsoleOutputCP=lambda: 936))
    )
    monkeypatch.setattr("se_manager.desktop.ctypes", fake)

    assert console_encoding() == "cp936"


def test_console_encoding_without_console_is_utf8(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = types.SimpleNamespace(
        windll=types.SimpleNamespace(kernel32=types.SimpleNamespace(GetConsoleOutputCP=lambda: 0))
    )
    monkeypatch.setattr("se_manager.desktop.ctypes", fake)

    assert console_encoding() == "utf-8"


def test_ensure_std_streams_fills_missing_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    """窗口子系统下 stdout/stderr 是 None，直接 print 会抛 AttributeError。"""
    monkeypatch.setattr("se_manager.desktop.attach_parent_console", lambda: False)
    original = (sys.stdout, sys.stderr)
    sys.stdout = None  # type: ignore[assignment]
    sys.stderr = None  # type: ignore[assignment]
    try:
        ensure_std_streams()
        out = sys.stdout
        assert out is not None
        out.write("")
        assert sys.stderr is out
    finally:
        sink = sys.stdout
        sys.stdout, sys.stderr = original
        if sink is not None:
            sink.close()


def test_ensure_std_streams_leaves_existing_streams_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """开发态与 pytest 下标准流本来就有，不该去碰控制台。"""
    monkeypatch.setattr(
        "se_manager.desktop.attach_parent_console", lambda: pytest.fail("不该重新挂控制台")
    )

    ensure_std_streams()

    assert sys.stdout is not None and sys.stderr is not None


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
