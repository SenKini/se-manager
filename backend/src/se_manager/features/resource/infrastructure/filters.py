"""资源列表与导出的 WHERE 组装：列表只取一级，导出取一级 + 二级（R-012 / R-002）。"""

from __future__ import annotations

from typing import Any

from se_manager.core import sql

ROOT_ONLY = ("r.parent_id IS NULL", "r.level = 0")


def build(
    *,
    parent_id: int | None = None,
    type_id: int | None = None,
    keyword: str | None = None,
    author_id: int | None = None,
    correction_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    root_only: bool = True,
) -> tuple[str, list[Any]]:
    """按固定顺序拼条件：父级 → 类型 → 作者 → 修正情况 → 关键字 → 日期。

    parent_id 指定时只看该一级资源下的二级条目，不再叠加「只取一级」；
    root_only=False 供导出使用：导出要带二级资源，不能加 `level = 0`。
    """
    if parent_id is not None:
        where = sql.Where().add("r.parent_id = ?", parent_id)
    else:
        where = sql.Where(*(ROOT_ONLY if root_only else ()))
    where.equals("r.type_id", type_id).equals("r.author_id", author_id)
    where.equals("r.correction_id", correction_id)
    where.like_any(("r.title", "r.alias", "r.code"), keyword)
    if date_from:
        where.add("r.date >= ?", date_from)
    if date_to:
        where.add("r.date <= ?", date_to)
    return where.build()
