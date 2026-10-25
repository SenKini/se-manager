"""作者写用例：新增/编辑/批量删除，作者类型去重与删除级联（R-028 / R-029 / R-030）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence
from typing import Any

from se_manager.features.author.application import queries
from se_manager.features.author.application.errors import AuthorValidationError
from se_manager.features.author.domain import models
from se_manager.features.author.infrastructure import repository
from se_manager.features.log.application.writer import write_log

RESOURCE_TYPE_PARENT_ID = 2


class _Unset:
    """区分「没传该字段」与「传了 null」。"""


UNSET = _Unset()


def create_author(
    conn: sqlite3.Connection,
    *,
    name: str,
    favorite_status_id: int | None = None,
    deadline: str | None = None,
    remark: str | None = None,
    type_ids: Sequence[int] | None = None,
) -> dict[str, Any]:
    normalized_name = models.normalize_name(name)
    normalized_types = models.normalize_type_ids(type_ids or [])
    labels = _type_labels(conn, normalized_types)
    author_id = repository.insert_author(
        conn,
        {
            "name": normalized_name,
            "favorite_status_id": models.normalize_favorite_status(favorite_status_id),
            "deadline": models.normalize_deadline(deadline),
            "remark": models.normalize_remark(remark),
        },
    )
    repository.replace_types(conn, author_id, normalized_types)
    types_text = "、".join(labels) if labels else "未设类型"
    write_log(conn, content=f"新增作者：{normalized_name}（类型：{types_text}）")
    return queries.get_detail(conn, author_id)


def update_author(
    conn: sqlite3.Connection,
    author_id: int,
    *,
    name: object = UNSET,
    favorite_status_id: object = UNSET,
    deadline: object = UNSET,
    remark: object = UNSET,
    type_ids: object = UNSET,
) -> dict[str, Any]:
    before = queries.get_detail(conn, author_id)
    data: dict[str, Any] = {}
    if name is not UNSET:
        data["name"] = models.normalize_name(name)
    if favorite_status_id is not UNSET:
        data["favorite_status_id"] = models.normalize_favorite_status(favorite_status_id)
    if deadline is not UNSET:
        data["deadline"] = models.normalize_deadline(deadline)
    if remark is not UNSET:
        data["remark"] = models.normalize_remark(remark)
    normalized_types: list[int] | None = None
    if type_ids is not UNSET:
        raw = type_ids if isinstance(type_ids, Iterable) else []
        normalized_types = models.normalize_type_ids(raw)
        _type_labels(conn, normalized_types)
    if data:
        repository.update_author(conn, author_id, data)
    if normalized_types is not None:
        repository.replace_types(conn, author_id, normalized_types)
    after = queries.get_detail(conn, author_id)
    parts = _diff_parts(before, after, data, normalized_types)
    if parts:
        write_log(conn, content=f"编辑作者 {after['name']}：" + "；".join(parts))
    return after


def delete_authors(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise AuthorValidationError("请选择要删除的作者")
    deleted: list[int] = []
    skipped: list[dict[str, Any]] = []
    labels: list[str] = []
    root_total = 0
    child_total = 0
    for author_id in wanted:
        row = repository.get_author(conn, author_id)
        if row is None:
            skipped.append({"id": author_id, "name": "", "reason": "作者不存在"})
            continue
        counts = repository.delete_author(conn, author_id)
        deleted.append(author_id)
        labels.append(str(row["name"]))
        root_total += counts["root_resources"]
        child_total += counts["child_resources"]
    if deleted:
        content = (
            f"删除作者：{'、'.join(labels)}"
            f"（连带一级资源 {root_total} 条、二级资源 {child_total} 条）"
        )
        if skipped:
            content += f"（跳过 {len(skipped)} 项）"
        write_log(conn, content=content)
    return {
        "deleted": deleted,
        "skipped": skipped,
        "root_resources": root_total,
        "child_resources": child_total,
    }


def _type_labels(conn: sqlite3.Connection, type_ids: Sequence[int]) -> list[str]:
    labels: list[str] = []
    for type_id in type_ids:
        row = repository.resource_type_row(conn, type_id)
        if row is None or row["parent_id"] != RESOURCE_TYPE_PARENT_ID:
            raise AuthorValidationError(f"作者类型必须是资源类型下的一级项: {type_id}")
        labels.append(str(row["label"]))
    return labels


def _diff_parts(
    before: dict[str, Any],
    after: dict[str, Any],
    data: dict[str, Any],
    type_ids: list[int] | None,
) -> list[str]:
    labels = {
        "name": "名称",
        "favorite_status_id": "收藏状态",
        "deadline": "截至日期",
        "remark": "备注",
    }
    parts = [
        f"{label_text} {_display(before.get(field))}→{_display(after.get(field))}"
        for field, label_text in labels.items()
        if field in data and _display(before.get(field)) != _display(after.get(field))
    ]
    if type_ids is not None:
        before_types = "、".join(str(item["label"]) for item in before.get("types", [])) or "无"
        after_types = "、".join(str(item["label"]) for item in after.get("types", [])) or "无"
        if before_types != after_types:
            parts.append(f"作者类型 {before_types}→{after_types}")
    return parts


def _display(value: object) -> str:
    if value is None or value == "":
        return "无"
    return str(value)
