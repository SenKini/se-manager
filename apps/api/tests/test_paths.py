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


def test_onefile_data_dir_sits_next_to_outer_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """onefile 子进程的 sys.executable 在 %TEMP% 解包目录，数据目录必须跟外层 exe。"""
    outer = (tmp_path / "软件" / "se-manager").resolve()
    extracted = tmp_path / "Temp" / "se-manager" / "2.5.0.0"
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "executable", str(extracted / "se-manager-2.5.0.exe"))
    monkeypatch.setattr(
        paths,
        "_compiled_attr",
        lambda name: str(outer) if name == "containing_dir" else None,
    )

    assert paths.executable_dir() == outer
    assert paths.default_data_dir() == outer
    assert paths.default_data_dir() != extracted


def test_process_executable_uses_compiled_process_image(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """onefile 下 sys.executable 是解包目录里的 python.exe，.NET 配置要跟进程镜像走。"""
    process_exe = (tmp_path / "Temp" / "se-manager" / "2.5.0.0" / "se-manager-2.5.0.exe").resolve()
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Temp" / "python.exe"))
    monkeypatch.setattr(
        paths,
        "_compiled_attr",
        lambda name: str(process_exe) if name == "process_exe" else None,
    )

    assert paths.process_executable() == process_exe


def test_executable_dir_falls_back_to_original_argv0(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    launch = tmp_path / "便携" / "se-manager-2.5.0.exe"
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(
        paths,
        "_compiled_attr",
        lambda name: str(launch) if name == "original_argv0" else None,
    )

    assert paths.executable_dir() == launch.parent.resolve()
