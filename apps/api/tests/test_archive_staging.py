"""覆盖归档的旧文件暂存：stage / restore / discard 三态（R-004）。"""

from __future__ import annotations

from pathlib import Path

from se_manager.features.archive.application import staging


def _file(path: Path) -> Path:
    path.write_text("x", encoding="utf-8")
    return path


def test_stage_moves_entries_into_trash(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    first = _file(data_dir / "ANIME_000001.zip")
    second = _file(data_dir / "ANIME_000002.zip")

    staged = staging.stage([first, second], data_dir)

    assert not first.exists()
    assert not second.exists()
    assert staged.directory is not None and staged.directory.name.startswith(".trash-")
    assert len(list(staged.directory.iterdir())) == 2
    assert staged.skipped == []


def test_restore_puts_entries_back_and_clears_trash(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    first = _file(data_dir / "ANIME_000001.zip")
    staged = staging.stage([first], data_dir)

    staged.restore()

    assert first.is_file()
    assert staged.directory is None
    assert list(data_dir.glob(".trash-*")) == []


def test_discard_removes_trash_permanently(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    first = _file(data_dir / "ANIME_000001.zip")
    staged = staging.stage([first], data_dir)

    staged.discard()

    assert not first.exists()
    assert staged.directory is None
    assert list(data_dir.glob(".trash-*")) == []


def test_stage_skips_outside_and_missing_paths(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    outside = _file(tmp_path / "outside.zip")

    staged = staging.stage([outside, tmp_path / "missing.zip"], data_dir)

    assert staged.moved == []
    assert staged.directory is None
    assert [item["reason"] for item in staged.skipped] == [
        "不在数据目录内，文件未暂存",
        "条目已不存在",
    ]
    assert outside.is_file()
