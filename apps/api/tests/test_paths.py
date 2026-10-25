"""运行路径解析测试（开发态落仓库内、打包态随 exe）。"""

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


def test_data_dir_when_frozen_sits_next_to_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exe_dir = tmp_path / "portable"
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "se-manager.exe"))

    assert paths.executable_dir() == exe_dir
    assert paths.default_data_dir() == exe_dir


def test_executable_dir_prefers_onefile_parent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # onefile 子进程里 sys.executable 指向 %TEMP% 解包目录，数据要跟着真正的 exe 走
    unpacked = tmp_path / "temp" / "se-manager" / "2.0.0.0"
    portable = tmp_path / "portable"
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(paths, "onefile_parent_dir", lambda: portable)
    monkeypatch.setattr(sys, "executable", str(unpacked / "se-manager.exe"))

    assert paths.executable_dir() == portable
    assert paths.default_data_dir() == portable


def test_onefile_parent_dir_ignores_missing_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(paths.ONEFILE_PARENT_ENV, raising=False)

    assert paths.onefile_parent_dir() is None


def test_onefile_parent_dir_ignores_invalid_pid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(paths.ONEFILE_PARENT_ENV, "not-a-pid")

    assert paths.onefile_parent_dir() is None
