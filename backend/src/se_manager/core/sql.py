"""SQL 片段拼装：WHERE 子句与列头排序的公共部分。

各 feature 的过滤字段不同，但「按加入顺序累积子句与参数」「多列同模式 LIKE」
「空值置后 + COLLATE NOCASE + id 兜底」是同一件事。写四遍的代价不是行数，
而是子句与参数错位这类只有跑到接口层才暴露的缺陷。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


class Where:
    """累积 WHERE 条件；没有条件时给出 `1 = 1`，调用方不必特判空表。"""

    __slots__ = ("_clauses", "_params")

    def __init__(self, *clauses: str) -> None:
        self._clauses = list(clauses)
        self._params: list[Any] = []

    def add(self, clause: str, *params: Any) -> Where:
        self._clauses.append(clause)
        self._params.extend(params)
        return self

    def equals(self, column: str, value: object) -> Where:
        if value is None or value == "":
            return self
        return self.add(f"{column} = ?", value)

    def like_any(self, columns: Sequence[str], value: str | None) -> Where:
        """多列共用同一个 `%value%`：`(a LIKE ? OR b LIKE ?)`。"""
        if not value:
            return self
        pattern = f"%{value}%"
        joined = " OR ".join(f"{column} LIKE ?" for column in columns)
        clause = joined if len(columns) == 1 else f"({joined})"
        return self.add(clause, *([pattern] * len(columns)))

    def build(self) -> tuple[str, list[Any]]:
        return (" AND ".join(self._clauses) or "1 = 1"), list(self._params)


def order_by(
    sort_by: str | None,
    sort_order: str | None,
    columns: Mapping[str, str],
    *,
    default: str,
    tiebreak: str,
) -> str:
    """列头排序：白名单表达式 + 空值置后 + 大小写不敏感 + tiebreak 兜底。

    columns 是「前端列名 -> SQL 表达式」的白名单，排序字段不走拼接参数，
    因此只能命中登记过的列。
    """
    if sort_by is None:
        return f"ORDER BY {default}"
    expression = columns[sort_by]
    direction = "DESC" if sort_order == "desc" else "ASC"
    return (
        f"ORDER BY ({expression} IS NULL) ASC, {expression} COLLATE NOCASE {direction}, "
        f"{tiebreak} {direction}"
    )
