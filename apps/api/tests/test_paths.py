"""运行路径解析测试（数据目录随 exe 走）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from se_manager.core import paths


def test_data_dir_in_dev_is_user_data_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: False)

    data_dir = paths.default_data_dir()

    assert data_dir.name == "se-manager"
    assert data_dir != paths.executable_dir()


def test_data_dir_when_frozen_sits_next_to_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exe_dir = tmp_path / "portable"
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "se-manager.exe"))

    assert paths.executable_dir() == exe_dir
    assert paths.default_data_dir() == exe_dir
