"""资源只读校验规则：标题 / 类型层级 / 引用 / 日期 / 路径（R-005 / R-006）。"""

from __future__ import annotations

from pathlib import Path

from se_manager.core.db import Database
from se_manager.features.resource.application import checks

COMIC = 201
ANIME = 203
EPISODE = 606


def _author_id(database: Database) -> int:
    with database.transaction() as conn:
        conn.execute("INSERT INTO author (name) VALUES ('校验用作者')")
        return int(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])


def test_blank_title_is_reported(database: Database) -> None:
    with database.session() as conn:
        assert checks.issues(conn, checks.Draft(title="   ")) == ["标题不能为空"]


def test_unknown_type_is_reported(database: Database) -> None:
    with database.session() as conn:
        assert checks.issues(conn, checks.Draft(title="甲", type_id=999)) == ["资源类型不存在: 999"]


def test_root_rejects_second_level_type(database: Database) -> None:
    with database.session() as conn:
        draft = checks.Draft(title="甲", type_id=EPISODE)
        assert checks.issues(conn, draft) == [f"一级资源只能使用一级资源类型: {EPISODE}"]
        assert checks.issues(conn, draft, root=False) == []


def test_child_type_must_follow_parent(database: Database) -> None:
    with database.session() as conn:
        assert checks.child_type_issue(conn, ANIME, EPISODE) is None
        assert checks.child_type_issue(conn, ANIME, ANIME) is None
        assert checks.child_issues(conn, ANIME, COMIC) == [
            "二级资源的类型必须是上级类型或其下的二级类型"
        ]


def test_child_cannot_have_grandchild(database: Database) -> None:
    with database.session() as conn:
        assert checks.child_issues(conn, ANIME, EPISODE, parent_level=1) == [
            "最多两级，二级资源下不能再挂子级"
        ]


def test_missing_child_path_outside_parent_is_reported(database: Database, tmp_path: Path) -> None:
    parent = tmp_path / "父目录"
    parent.mkdir()
    with database.session() as conn:
        assert (
            checks.child_issues(
                conn, ANIME, EPISODE, parent_path=parent, child_path=parent / "第 1 集.mp4"
            )
            == []
        )
        assert checks.child_issues(
            conn, ANIME, EPISODE, parent_path=parent, child_path=tmp_path / "别处"
        ) == [f"二级资源必须位于一级资源目录内: {tmp_path / '别处'}"]


def test_missing_author_and_correction_are_reported(database: Database) -> None:
    author_id = _author_id(database)
    with database.session() as conn:
        assert checks.reference_issues(conn, author_id, None) == []
        assert checks.reference_issues(conn, 999999, 999999) == [
            "作者不存在: 999999",
            "修正情况不存在: 999999",
        ]


def test_bad_date_is_reported() -> None:
    assert checks.date_issue("2026-02-30") == "日期不是 YYYY-MM-DD：2026-02-30"
    assert checks.date_issue("2026-02-28") is None
    assert checks.date_issue("") is None


def test_missing_file_path_is_reported(tmp_path: Path) -> None:
    existing = tmp_path / "存在.zip"
    existing.write_text("x", encoding="utf-8")
    assert checks.path_issue(str(existing)) is None
    assert checks.path_issue(str(tmp_path / "不存在.zip")) == (
        f"文件路径不存在：{tmp_path / '不存在.zip'}"
    )


def test_issues_keep_fixed_order(database: Database) -> None:
    draft = checks.Draft(title="", type_id=999, author_id=999999, date="2025-13-45")
    with database.session() as conn:
        assert checks.issues(conn, draft) == [
            "标题不能为空",
            "资源类型不存在: 999",
            "作者不存在: 999999",
            "日期不是 YYYY-MM-DD：2025-13-45",
        ]
