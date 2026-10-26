"""资源写入的类型层级与引用校验（一级/二级类型、作者与修正情况外键）。"""

from __future__ import annotations

import sqlite3

from se_manager.features.resource.application.errors import ValidationError
from se_manager.features.resource.domain.models import RESOURCE_TYPE_ROOT_ID
from se_manager.features.resource.infrastructure import references, repository


def ensure_type(conn: sqlite3.Connection, type_id: int | None) -> None:
    if type_id is None:
        return
    if not repository.type_belongs_to_resources(conn, type_id):
        raise ValidationError(f"资源类型不存在: {type_id}")


def ensure_root_type(conn: sqlite3.Connection, type_id: int | None) -> None:
    """一级资源只能用一级资源类型（201–205），不能直接用二级类型（如 606 剧集）。"""
    if type_id is None:
        return
    ensure_type(conn, type_id)
    if repository.type_parent_id(conn, type_id) != RESOURCE_TYPE_ROOT_ID:
        raise ValidationError(f"一级资源只能使用一级资源类型: {type_id}")


def ensure_child_type(
    conn: sqlite3.Connection, parent_type_id: object, type_id: int | None
) -> None:
    """二级资源只能沿用上级类型，或选上级类型下的三级类型（如 203 动画 → 606 剧集）。"""
    if type_id is None or parent_type_id is None:
        return
    parent_id = int(str(parent_type_id))
    if type_id == parent_id or repository.type_parent_id(conn, type_id) == parent_id:
        return
    raise ValidationError("二级资源的类型必须是上级类型或其下的二级类型")


def ensure_type_for_resource(
    conn: sqlite3.Connection, resource_id: int, type_id: int | None
) -> None:
    """改类型时按层级校验：一级资源只能用一级类型，二级只能沿用上级或其下的二级类型。"""
    row = repository.get_resource(conn, resource_id)
    if row is None:
        return
    if row["parent_id"] is None:
        ensure_root_type(conn, type_id)
        return
    parent = repository.get_resource(conn, int(row["parent_id"]))
    if parent is None:
        return
    ensure_child_type(conn, parent["type_id"], type_id)


def ensure_references(conn: sqlite3.Connection, author_id: object, correction_id: object) -> None:
    """作者与修正情况是外键：先查存在性，避免落库时抛 IntegrityError 变 500。"""
    if author_id is not None and not references.author_exists(conn, int(str(author_id))):
        raise ValidationError(f"作者不存在: {author_id}")
    if correction_id is not None and not references.type_exists(conn, int(str(correction_id))):
        raise ValidationError(f"修正情况不存在: {correction_id}")
