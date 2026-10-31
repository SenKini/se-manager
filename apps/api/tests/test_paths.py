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


def test_onefile_parent_logic_is_gone() -> None:
    """改便携版后不能再有 onefile 父进程路径解析，否则数据目录会跟错。"""
    source = Path(paths.__file__).read_text(encoding="utf-8")

    assert "NUITKA_ONEFILE_PARENT" not in source
    assert "onefile_parent_dir" not in source
    assert "_process_image_path" not in source
