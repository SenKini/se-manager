"""资源列表与导出的 WHERE 组装：列表只取一级，导出取一级 + 二级（R-012 / R-002）。"""

from __future__ import annotations

from typing import Any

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
    if parent_id is None:
        clauses = list(ROOT_ONLY) if root_only else ["1 = 1"]
        params: list[Any] = []
    else:
        clauses = ["r.parent_id = ?"]
        params = [parent_id]
    for column, value in (("type_id", type_id), ("author_id", author_id)):
        if value is not None:
            clauses.append(f"r.{column} = ?")
            params.append(value)
    if correction_id is not None:
        clauses.append("r.correction_id = ?")
        params.append(correction_id)
    if keyword:
        clauses.append("(r.title LIKE ? OR r.alias LIKE ? OR r.code LIKE ?)")
        params.extend([f"%{keyword}%"] * 3)
    if date_from:
        clauses.append("r.date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("r.date <= ?")
        params.append(date_to)
    return " AND ".join(clauses), params
