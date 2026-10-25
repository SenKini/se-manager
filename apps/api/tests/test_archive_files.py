"""归档文件操作：编号命名、目录整体移动、同名冲突与回滚（R-006 / R-011）。"""

from __future__ import annotations

from pathlib import Path

import pytest

from se_manager.features.archive.infrastructure import files


def test_move_into_renames_with_code_and_keeps_suffix(tmp_path: Path) -> None:
    source = tmp_path / "src" / "某部动画.zip"
    source.parent.mkdir()
    source.write_text("zip", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()

    moved = files.move_into(source, target, "ANIME_000007")

    assert moved == target / "ANIME_000007.zip"
    assert moved.is_file()
    assert not source.exists()


def test_move_into_moves_whole_directory(tmp_path: Path) -> None:
    source = tmp_path / "src" / "剧集目录"
    source.mkdir(parents=True)
    (source / "01.mp4").write_text("a", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()

    moved = files.move_into(source, target, "ANIME_000008")

    assert moved.is_dir()
    assert (moved / "01.mp4").is_file()


def test_move_into_rejects_existing_target_and_missing_source(tmp_path: Path) -> None:
    target = tmp_path / "data"
    target.mkdir()
    (target / "COMIC_000001.zip").write_text("busy", encoding="utf-8")
    source = tmp_path / "a.zip"
    source.write_text("zip", encoding="utf-8")

    with pytest.raises(files.MoveError, match="同名"):
        files.move_into(source, target, "COMIC_000001")
    with pytest.raises(files.MoveError, match="不存在"):
        files.move_into(tmp_path / "missing.zip", target, "COMIC_000002")
    assert source.is_file()


def test_move_back_restores_original_location(tmp_path: Path) -> None:
    source = tmp_path / "src" / "a.zip"
    source.parent.mkdir()
    source.write_text("zip", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()
    moved = files.move_into(source, target, "COMIC_000003")

    files.move_back(moved, source)

    assert source.is_file()
    assert not moved.exists()


def test_scan_directory_lists_one_level_of_children(tmp_path: Path) -> None:
    scope = tmp_path / "scope"
    (scope / "合集").mkdir(parents=True)
    (scope / "合集" / "01.mp4").write_text("a", encoding="utf-8")
    (scope / "单集.mp4").write_text("b", encoding="utf-8")

    entries = files.scan_directory(scope)

    assert [entry.name for entry in entries] == ["合集", "单集.mp4"]
    assert entries[0].is_dir
    assert [child.name for child in entries[0].children] == ["01.mp4"]
    assert entries[0].size_bytes > 0
    assert entries[1].modified_at


def test_rename_path_moves_within_parent(tmp_path: Path) -> None:
    path = tmp_path / "01.mp4"
    path.write_text("a", encoding="utf-8")

    renamed = files.rename_path(path, "02.mp4")

    assert renamed == tmp_path / "02.mp4"
    with pytest.raises(files.MoveError, match="不合法"):
        files.rename_path(renamed, "a/b.mp4")
