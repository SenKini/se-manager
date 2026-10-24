"""桌面入口中与 GUI 无关的部分。"""

from __future__ import annotations

import logging
import socket
import urllib.request
from pathlib import Path

import pytest

from se_manager.core.config import Settings
from se_manager.core.logging import configure_logging
from se_manager.desktop import pick_port, start_server, wait_until_healthy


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


def test_desktop_keeps_file_logging(settings: Settings, tmp_path: Path) -> None:
    """桌面入口先配好落盘日志，应用工厂不能把它重置掉。"""
    log_file = tmp_path / "logs" / "test.log"
    configure_logging("INFO", log_file=log_file)
    resolved = settings.model_copy(update={"web_dist": tmp_path / "web"})
    handle = start_server(resolved)
    try:
        logging.getLogger("se_manager.test").info("hello")
    finally:
        handle.stop()
    logging.shutdown()
    assert "hello" in log_file.read_text(encoding="utf-8")
