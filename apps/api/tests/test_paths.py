"""运行路径解析测试（开发态落仓库内、onefile 打包态随外层 exe）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from se_manager.core import paths


def test_data_dir_in_dev_lives_in_workspace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: False)

    data_dir = paths.default_data_dir()

    assert data_dir == paths.bundle_root() / "build" / "data"
    assert data_dir.name == "data"
    # 不能退回系统用户目录（受限环境写不进去）。
    assert "AppData" not in str(data_dir)


def test_bundle_root_is_dev_repo_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: False)

    assert paths.default_web_dist() == paths.bundle_root() / "apps" / "web" / "dist"
    assert paths.default_migrations_dir() == paths.bundle_root() / "apps" / "api" / "migrations"


def test_onefile_payload_is_meipass_but_data_follows_outer_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """onefile 把 payload 解压到 _MEIPASS；数据目录必须跟外层 exe，不能被清掉。"""
    outer = (tmp_path / "软件" / "se-manager").resolve()
    extracted = (tmp_path / "Temp" / "_MEI123456").resolve()
    extracted.mkdir(parents=True)
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "executable", str(outer / "se-manager-2.5.0.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(extracted), raising=False)

    assert paths.bundle_root() == extracted
    assert paths.default_web_dist() == extracted / "web"
    assert paths.default_migrations_dir() == extracted / "migrations"
    assert paths.executable_dir() == outer
    assert paths.default_data_dir() == outer
    assert paths.default_data_dir() != extracted


def test_dotnet_config_comes_from_payload(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """中文路径靠随包的 windows-app.config，位置就是 _MEIPASS 根目录。"""
    extracted = (tmp_path / "Temp" / "_MEI123456").resolve()
    extracted.mkdir(parents=True)
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "_MEIPASS", str(extracted), raising=False)

    assert paths.dotnet_config_path() is None

    config = extracted / paths.DOTNET_CONFIG_NAME
    config.write_text("<configuration />", encoding="utf-8")
    assert paths.dotnet_config_path() == config


def test_dotnet_config_absent_in_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: False)

    assert paths.dotnet_config_path() is None
