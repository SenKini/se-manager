"""打包脚本形态测试：便携版必须是 standalone 目录，不再回到 onefile。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

BUILD_SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "nuitka" / "build.py"


def _load_build_module() -> object:
    spec = importlib.util.spec_from_file_location("packaging_build", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_nuitka_command_builds_a_portable_directory() -> None:
    module = _load_build_module()
    command = module.nuitka_command()

    assert "--mode=standalone" in command
    assert not any(argument.startswith("--onefile") for argument in command)
    assert f"--output-folder-name={module.DIST_NAME}" in command
    assert f"--output-filename={module.EXE_NAME}" in command


def test_portable_output_paths_are_deterministic() -> None:
    module = _load_build_module()

    assert module.DIST_DIR.name == module.DIST_NAME
    assert module.EXE_NAME == module.DIST_NAME + ".exe"
    assert module.ZIP_PATH.name == module.DIST_NAME + "-portable.zip"
