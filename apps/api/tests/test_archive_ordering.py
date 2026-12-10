"""扫描顺序与资源管理器一致：目录在前、数字按数值、大小写不决定先后。"""

from __future__ import annotations

from pathlib import Path

from se_manager.features.archive.infrastructure.ordering import sort_paths


def _names(paths: list[Path]) -> list[str]:
    return [path.name for path in paths]


def test_directories_come_before_files(tmp_path: Path) -> None:
    (tmp_path / "b-file.txt").write_text("x", encoding="utf-8")
    (tmp_path / "a-dir").mkdir()

    assert _names(sort_paths(tmp_path.iterdir())) == ["a-dir", "b-file.txt"]


def test_numbers_compare_by_value_not_by_text(tmp_path: Path) -> None:
    for name in ("第10集.mp4", "第2集.mp4", "第1集.mp4"):
        (tmp_path / name).write_text("x", encoding="utf-8")

    assert _names(sort_paths(tmp_path.iterdir())) == ["第1集.mp4", "第2集.mp4", "第10集.mp4"]


def test_name_case_does_not_decide_order(tmp_path: Path) -> None:
    (tmp_path / "Beta.txt").write_text("x", encoding="utf-8")
    (tmp_path / "alpha.txt").write_text("x", encoding="utf-8")

    assert _names(sort_paths(tmp_path.iterdir())) == ["alpha.txt", "Beta.txt"]
