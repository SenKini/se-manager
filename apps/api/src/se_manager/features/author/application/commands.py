"""作者写用例：新增/编辑/批量删除，作者类型去重与删除级联（R-028 / R-029 / R-030）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from se_manager.core.logfmt import changed, display, entry, field, ref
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
    labels = _type_refs(conn, normalized_types)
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
    write_log(
        conn,
        content=entry(
            f"新增作者：{normalized_name}",
            after=[
                field("作者类型", types_text),
                field("收藏状态", _favorite_ref(conn, favorite_status_id)),
                field("截至日期", deadline),
                field("备注", remark),
            ],
        ),
    )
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
    old_rows, new_rows = _diff_parts(before, after, data, normalized_types)
    if new_rows:
        write_log(
            conn, content=entry(f"编辑作者：{after['name']}", before=old_rows, after=new_rows)
        )
    return after


def _batch_fields(
    conn: sqlite3.Connection,
    favorite_status_id: object,
    deadline: object,
    type_ids: object,
) -> tuple[dict[str, Any], dict[str, object], list[int] | None, str | None]:
    data: dict[str, Any] = {}
    labels: dict[str, object] = {}
    if favorite_status_id is not UNSET:
        data["favorite_status_id"] = models.normalize_favorite_status(favorite_status_id)
        labels["收藏状态"] = _favorite_ref(conn, data["favorite_status_id"])
    if deadline is not UNSET:
        data["deadline"] = models.normalize_deadline(deadline)
        labels["截至日期"] = data["deadline"]
    normalized_types: list[int] | None = None
    type_text: str | None = None
    if type_ids is not UNSET:
        raw = type_ids if isinstance(type_ids, Iterable) else []
        normalized_types = models.normalize_type_ids(raw)
        type_text = "、".join(_type_refs(conn, normalized_types)) or "无"
    return data, labels, normalized_types, type_text


def batch_update_authors(
    conn: sqlite3.Connection,
    author_ids: list[int],
    *,
    favorite_status_id: object = UNSET,
    deadline: object = UNSET,
    type_ids: object = UNSET,
) -> dict[str, Any]:
    """批量填写作者字段：只改传入的字段。"""
    data, labels, normalized_types, type_text = _batch_fields(
        conn, favorite_status_id, deadline, type_ids
    )
    if not data and normalized_types is None:
        raise AuthorValidationError("请选择要填写的字段")
    wanted = list(dict.fromkeys(author_ids))
    if not wanted:
        raise AuthorValidationError("请选择要填写的作者")
    updated: list[int] = []
    skipped: list[dict[str, Any]] = []
    for author_id in wanted:
        if repository.get_author(conn, author_id) is None:
            skipped.append({"id": author_id, "name": "", "reason": "作者不存在"})
            continue
        if data:
            repository.update_author(conn, author_id, data)
        if normalized_types is not None:
            repository.replace_types(conn, author_id, normalized_types)
        updated.append(author_id)
    if updated:
        rows = [field("条目", f"{len(updated)} 位")]
        rows.extend(field(label, value) for label, value in labels.items())
        if type_text is not None:
            rows.append(field("作者类型", type_text))
        if skipped:
            rows.append(field("跳过", f"{len(skipped)} 位"))
        write_log(conn, content=entry(f"批量填写作者：{len(updated)} 条", after=rows))
    return {"updated": updated, "skipped": skipped}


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
        rows = [
            field("一级资源", f"{root_total} 条"),
            field("二级资源", f"{child_total} 条"),
        ]
        if skipped:
            rows.append(field("跳过", f"{len(skipped)} 项"))
            rows.extend(
                field("跳过原因", f"{item['name'] or item['id']}（{item['reason']}）")
                for item in skipped
            )
        write_log(conn, content=entry(f"删除作者：{'、'.join(labels)}", before=rows))
    return {
        "deleted": deleted,
        "skipped": skipped,
        "root_resources": root_total,
        "child_resources": child_total,
    }


def _shown(detail: dict[str, Any], name: str) -> object:
    if name == "favorite_status_id":
        return ref(detail.get("favorite_status_label"), detail.get("favorite_status_key"))
    return detail.get(name)


def _type_refs_of(types: Iterable[Mapping[str, Any]] | None) -> list[str]:
    return [
        ref(item.get("label"), item.get("key")) for item in types or () if isinstance(item, dict)
    ]


def _type_refs(conn: sqlite3.Connection, type_ids: Sequence[int]) -> list[str]:
    refs: list[str] = []
    for type_id in type_ids:
        row = repository.resource_type_row(conn, type_id)
        if row is None or row["parent_id"] != RESOURCE_TYPE_PARENT_ID:
            raise AuthorValidationError(f"作者类型必须是资源类型下的一级项: {type_id}")
        refs.append(ref(row["label"], row["key"]))
    return refs


def _favorite_ref(conn: sqlite3.Connection, status_id: int | None) -> str | None:
    if status_id is None:
        return None
    row = repository.resource_type_row(conn, status_id)
    return None if row is None else ref(row["label"], row["key"])


def _type_labels(conn: sqlite3.Connection, type_ids: Sequence[int]) -> list[str]:
    labels: list[str] = []
    for type_id in type_ids:
        row = repository.resource_type_row(conn, type_id)
        if row is None or row["parent_id"] != RESOURCE_TYPE_PARENT_ID:
            raise AuthorValidationError(f"作者类型必须是资源类型下的一级项: {type_id}")
        labels.append(str(row["label"]))
    return labels


def _favorite_label(conn: sqlite3.Connection, status_id: int | None) -> str | None:
    if status_id is None:
        return None
    row = repository.resource_type_row(conn, status_id)
    return None if row is None else str(row["label"])


def _diff_parts(
    before: dict[str, Any],
    after: dict[str, Any],
    data: dict[str, Any],
    type_ids: list[int] | None,
) -> tuple[list[str], list[str]]:
    labels = {
        "name": "名称",
        "favorite_status_id": "收藏状态",
        "deadline": "截至日期",
        "remark": "备注",
    }
    old_rows: list[str] = []
    new_rows: list[str] = []
    for name, label_text in labels.items():
        if name not in data:
            continue
        old_value = _shown(before, name)
        new_value = _shown(after, name)
        if display(old_value) == display(new_value):
            continue
        old_row, new_row = changed(label_text, old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    if type_ids is not None:
        before_types = "、".join(_type_refs_of(before.get("types"))) or "无"
        after_types = "、".join(_type_refs_of(after.get("types"))) or "无"
        if before_types != after_types:
            old_row, new_row = changed("作者类型", before_types, after_types)
            old_rows.append(old_row)
            new_rows.append(new_row)
    return old_rows, new_rows
