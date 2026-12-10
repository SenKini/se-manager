"""SQL 片段拼装：子句与参数的顺序、排序白名单、空条件兜底。"""

from __future__ import annotations

import pytest

from se_manager.core import sql


def test_empty_where_is_always_true() -> None:
    assert sql.Where().build() == ("1 = 1", [])


def test_clauses_and_params_keep_insertion_order() -> None:
    where = sql.Where().like_any(("a.name", "a.alias"), "x").equals("a.type_id", 3)
    where.add("a.date >= ?", "2025-01-01")

    assert where.build() == (
        "(a.name LIKE ? OR a.alias LIKE ?) AND a.type_id = ? AND a.date >= ?",
        ["%x%", "%x%", 3, "2025-01-01"],
    )


def test_equals_skips_none_and_empty_string() -> None:
    assert sql.Where().equals("a.type_id", None).equals("a.key", "").build() == ("1 = 1", [])


def test_like_any_skips_empty_keyword() -> None:
    assert sql.Where().like_any(("a.name",), "").build() == ("1 = 1", [])
    assert sql.Where().like_any(("a.name",), "k").build() == ("a.name LIKE ?", ["%k%"])


def test_order_by_uses_default_without_sort_field() -> None:
    ordered = sql.order_by(
        None, None, {"name": "a.name"}, default="a.name, a.id ASC", tiebreak="a.id"
    )

    assert ordered == "ORDER BY a.name, a.id ASC"


def test_order_by_puts_nulls_last_and_ties_by_id() -> None:
    ordered = sql.order_by(
        "name", "asc", {"name": "a.name"}, default="a.id", tiebreak="a.id"
    )

    assert ordered == "ORDER BY (a.name IS NULL) ASC, a.name COLLATE NOCASE ASC, a.id ASC"


def test_order_by_only_accepts_registered_columns() -> None:
    """排序字段来自前端，必须命中白名单，不能拼进 SQL。"""
    with pytest.raises(KeyError):
        sql.order_by(
            "id; DROP TABLE author",
            None,
            {"name": "a.name"},
            default="a.id",
            tiebreak="a.id",
        )
