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
    source = tmp_path / "src" / "剧集目录.2.5.1"
    source.mkdir(parents=True)
    (source / "01.mp4").write_text("a", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()

    moved = files.move_into(source, target, "ANIME_000008")

    assert moved == target / "ANIME_000008"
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


def test_check_move_returns_none_when_movable(tmp_path: Path) -> None:
    source = tmp_path / "a.zip"
    source.write_text("zip", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()

    assert files.check_move(source, target, "COMIC_000010") is None
    assert source.is_file()


def test_check_move_reports_missing_source_and_target(tmp_path: Path) -> None:
    target = tmp_path / "data"
    target.mkdir()
    source = tmp_path / "a.zip"
    source.write_text("zip", encoding="utf-8")

    assert "源路径不存在" in str(files.check_move(tmp_path / "missing.zip", target, "COMIC_000011"))
    assert "目标目录不存在" in str(files.check_move(source, tmp_path / "nope", "COMIC_000011"))


def test_check_move_reports_name_conflict_without_moving(tmp_path: Path) -> None:
    source = tmp_path / "a.zip"
    source.write_text("zip", encoding="utf-8")
    target = tmp_path / "data"
    target.mkdir()
    (target / "COMIC_000012.zip").write_text("busy", encoding="utf-8")

    reason = files.check_move(source, target, "COMIC_000012")

    assert reason is not None and "同名" in reason
    assert source.is_file()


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


def test_list_entries_returns_direct_children_only(tmp_path: Path) -> None:
    scope = tmp_path / "下载目录"
    (scope / "子目录").mkdir(parents=True)
    (scope / "01.mp4").write_text("abcd", encoding="utf-8")
    (scope / "子目录" / "更深层.mp4").write_text("x", encoding="utf-8")

    entries = files.list_entries(scope)

    assert [entry.name for entry in entries] == ["子目录", "01.mp4"]
    assert entries[0].is_dir is True
    # 只扫一层：不带 children、也不递归统计大小
    assert entries[0].children == ()
    assert entries[0].size_bytes == 0
    assert entries[1].size_bytes == 4


def test_list_entries_rejects_file_scope(tmp_path: Path) -> None:
    scope = tmp_path / "单文件.mp4"
    scope.write_text("x", encoding="utf-8")

    with pytest.raises(files.MoveError, match="目录不存在"):
        files.list_entries(scope)


def test_prune_empty_dir_removes_emptied_directory(tmp_path: Path) -> None:
    scope = tmp_path / "2025冬番"
    scope.mkdir()

    assert files.prune_empty_dir(scope, protected=(tmp_path / "media",)) is True
    assert not scope.exists()


def test_prune_empty_dir_keeps_directory_with_entries(tmp_path: Path) -> None:
    scope = tmp_path / "2025冬番"
    scope.mkdir()
    (scope / "没勾选.mp4").write_text("a", encoding="utf-8")

    assert files.prune_empty_dir(scope, protected=()) is False
    assert scope.is_dir()
    assert (scope / "没勾选.mp4").is_file()


def test_prune_empty_dir_never_touches_protected_or_missing(tmp_path: Path) -> None:
    main = tmp_path / "archive"
    main.mkdir()
    missing = tmp_path / "不存在"
    single = tmp_path / "单文件.mp4"
    single.write_text("x", encoding="utf-8")

    assert files.prune_empty_dir(main, protected=(main,)) is False
    assert files.prune_empty_dir(missing, protected=(main,)) is False
    assert files.prune_empty_dir(single, protected=(main,)) is False
    assert main.is_dir()
