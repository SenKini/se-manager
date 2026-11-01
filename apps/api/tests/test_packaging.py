"""打包脚本形态测试：onefile 单文件 + 中文路径的 .NET 加载配置。"""

from __future__ import annotations

import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

BUILD_SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "nuitka" / "build.py"


def _load_build_module() -> object:
    spec = importlib.util.spec_from_file_location("packaging_build", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_nuitka_command_builds_one_single_file() -> None:
    module = _load_build_module()
    command = module.nuitka_command()

    assert "--onefile" in command
    assert not any(argument.startswith("--mode=") for argument in command)
    assert "--onefile-cache-mode=cached" in command
    assert f"--onefile-tempdir-spec={module.ONEFILE_CACHE_SPEC}" in command
    assert f"--output-filename={module.EXE_NAME}" in command
    if module.sys.platform == "win32":
        # 从终端启动时附着控制台，启动/解包错误可见。
        assert "--windows-console-mode=attach" in command


def test_dotnet_config_ships_next_to_inner_exe() -> None:
    """中文路径下 .NET 需要 loadFromRemoteSources，配置必须随包解压成 <exe>.config。"""
    module = _load_build_module()

    assert module.APP_CONFIG_DEST == module.EXE_NAME + ".config"
    assert (
        f"--include-data-file={module.APP_CONFIG}={module.APP_CONFIG_DEST}"
        in module.nuitka_command()
    )
    node = ET.parse(module.APP_CONFIG).getroot().find("./runtime/loadFromRemoteSources")
    assert node is not None
    assert node.get("enabled", "").lower() == "true"


def test_windows_integrity_label_is_normalized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """低完整性标签的构建目录会让 exe 以低权限运行，必须标回 Medium。"""
    module = _load_build_module()
    calls: list[list[str]] = []

    class Result:
        returncode = 0

    def fake_run(command: list[str], **kwargs: object) -> Result:
        calls.append(command)
        return Result()

    monkeypatch.setattr(module.sys, "platform", "win32")
    monkeypatch.setattr(module.subprocess, "run", fake_run)
    exe = tmp_path / "se-manager-2.5.0.exe"
    exe.write_bytes(b"x")

    module.normalize_integrity_label(exe)

    assert calls == [["icacls", str(exe), "/setintegritylevel", "Medium"]]


def test_process_integrity_rid_reads_current_process() -> None:
    module = _load_build_module()
    rid = module.process_integrity_rid()

    if module.sys.platform == "win32":
        assert rid is not None
        assert rid >= 0x1000
    else:
        assert rid is None


def test_low_integrity_build_process_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """打包进程本身是 Low 时无法升级产物标签，必须尽早失败并给出修复命令。"""
    module = _load_build_module()
    monkeypatch.setattr(module, "process_integrity_rid", lambda: 0x1000)

    with pytest.raises(SystemExit) as excinfo:
        module.ensure_medium_integrity()

    message = str(excinfo.value)
    assert "/setintegritylevel Medium" in message
    assert "icacls" in message


def test_medium_integrity_build_process_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _load_build_module()
    monkeypatch.setattr(module, "process_integrity_rid", lambda: 0x2000)

    module.ensure_medium_integrity()


def test_integrity_label_failure_fails_the_build(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """icacls 失败要中断构建，不能只打印警告后继续产出打不开的 exe。"""
    module = _load_build_module()

    class Result:
        returncode = 1299
        stderr = b"invalid label"

    monkeypatch.setattr(module.sys, "platform", "win32")
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: Result())
    exe = tmp_path / "se-manager-2.5.1.exe"
    exe.write_bytes(b"x")

    with pytest.raises(SystemExit) as excinfo:
        module.normalize_integrity_label(exe)

    assert "/setintegritylevel Medium" in str(excinfo.value)


def test_non_windows_build_skips_integrity_label(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module = _load_build_module()
    monkeypatch.setattr(module.sys, "platform", "linux")
    monkeypatch.setattr(module.subprocess, "run", lambda *args, **kwargs: pytest.fail("不应调用"))
    module.normalize_integrity_label(tmp_path / "se-manager")


def test_output_paths_mean_a_single_exe() -> None:
    module = _load_build_module()

    assert module.EXE_PATH == module.OUTPUT_DIR / module.EXE_NAME
    assert module.EXE_NAME.startswith(module.DIST_NAME)
    # 便携目录 / zip 形态的产物变量不应再存在（数据文件只进 onefile payload）。
    assert not hasattr(module, "DIST_DIR")
    assert not hasattr(module, "ZIP_PATH")
