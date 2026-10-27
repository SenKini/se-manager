"""目录配置写用例：保存校验、主目录切换与批量删除（R-031 / R-032 / R-034）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from se_manager.core.logfmt import changed, display, entry, field, ref
from se_manager.features.config.application import queries
from se_manager.features.config.application.errors import (
    ConfigPathMissingError,
    ConfigValidationError,
)
from se_manager.features.config.domain import models
from se_manager.features.config.infrastructure import repository
from se_manager.features.log.application.writer import write_log


class _Unset:
    """区分「没传该字段」与「传了 null」。"""


UNSET = _Unset()


def create_config(
    conn: sqlite3.Connection,
    *,
    path: str,
    type_id: int,
    is_main: bool = False,
) -> dict[str, Any]:
    label = _validate_type(conn, type_id)
    normalized = _require_directory(path)
    # 主目录用「先插普通行、再 set_main」两步：部分唯一索引不允许同类型并存两行 is_main=1。
    config_id = repository.insert_config(
        conn, {"path": normalized, "type_id": type_id, "is_main": False}
    )
    if is_main:
        repository.set_main(conn, config_id, type_id)
    rows = [field("目录类型", label)]
    if is_main:
        rows.append(field("主目录", "是"))
    write_log(conn, content=entry(f"新增目录配置：{normalized}", after=rows))
    return queries.get_detail(conn, config_id)


def update_config(
    conn: sqlite3.Connection,
    config_id: int,
    *,
    path: object = UNSET,
    type_id: object = UNSET,
    is_main: object = UNSET,
) -> dict[str, Any]:
    before = queries.get_detail(conn, config_id)
    data: dict[str, Any] = {}
    if path is not UNSET:
        data["path"] = _require_directory(path)
    target_type = before["type_id"]
    if type_id is not UNSET:
        target_type = int(str(type_id))
        _validate_type(conn, target_type)
        data["type_id"] = target_type
    # 先降级再改类型，避免撞上目标类型的部分唯一索引。
    demote = (is_main is not UNSET and not is_main) or (
        target_type != before["type_id"] and before["is_main"]
    )
    if demote:
        repository.clear_main(conn, config_id)
    if data:
        repository.update_config(conn, config_id, data)
    if is_main is not UNSET and is_main:
        repository.set_main(conn, config_id, target_type)
    after = queries.get_detail(conn, config_id)
    old_rows: list[str] = []
    new_rows: list[str] = []
    for name, label_text in (("path", "路径"), ("type_id", "目录类型"), ("is_main", "主目录")):
        old_value = _shown(before, name)
        new_value = _shown(after, name)
        if display(old_value) == display(new_value):
            continue
        old_row, new_row = changed(label_text, old_value, new_value)
        old_rows.append(old_row)
        new_rows.append(new_row)
    if new_rows:
        write_log(
            conn,
            content=entry(f"编辑目录配置：{after['path']}", before=old_rows, after=new_rows),
        )
    return after


def set_main(conn: sqlite3.Connection, config_id: int) -> dict[str, Any]:
    row = queries.get_detail(conn, config_id)
    type_id = row["type_id"]
    if type_id is None:
        raise ConfigValidationError("目录配置缺少目录类型，不能设为主目录")
    repository.set_main(conn, config_id, int(type_id))
    write_log(
        conn,
        content=entry(
            f"设为主目录：{row['path']}",
            before=[field("主目录", "否")],
            after=[
                field("主目录", "是"),
                field("目录类型", ref(row["type_label"], row["type_key"])),
            ],
        ),
    )
    return queries.get_detail(conn, config_id)


def delete_configs(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[str, Any]:
    wanted = list(dict.fromkeys(ids))
    if not wanted:
        raise ConfigValidationError("请选择要删除的目录配置")
    deleted: list[int] = []
    skipped: list[dict[str, Any]] = []
    labels: list[str] = []
    for config_id in wanted:
        row = repository.get_config(conn, config_id)
        if row is None:
            skipped.append({"id": config_id, "path": "", "reason": "目录配置不存在"})
            continue
        if row["is_main"]:
            skipped.append(
                {
                    "id": config_id,
                    "path": str(row["path"]),
                    "reason": "主目录需先切换为普通目录才能删除",
                }
            )
            continue
        repository.delete_configs(conn, [config_id])
        deleted.append(config_id)
        labels.append(str(row["path"]))
    if deleted:
        rows = [field("跳过", f"{len(skipped)} 项")] if skipped else []
        write_log(conn, content=entry(f"删除目录配置：{'、'.join(labels)}", before=rows))
    return {"deleted": deleted, "skipped": skipped}


def inspect_directory(path: object) -> dict[str, Any]:
    """表单实时校验：只读检查绝对/存在/可写，不创建目录（R-032）。"""
    return models.inspect_path(path)


def ensure_directory(path: object) -> dict[str, Any]:
    """目录不存在时由前端点「创建该目录」：创建后立即返回新的检查结果（R-032）。"""
    try:
        created = models.ensure_directory(path)
    except models.PathValidationError as error:
        raise ConfigValidationError(str(error)) from error
    return {**models.inspect_path(str(created)), "created": True}


def _require_directory(value: object) -> str:
    try:
        state = models.inspect_path(value)
    except models.PathValidationError as error:
        raise ConfigValidationError(str(error)) from error
    if not state["absolute"]:
        raise ConfigValidationError(str(state["reason"]))
    if state["is_file"]:
        raise ConfigValidationError(f"该路径不是目录: {state['path']}")
    if not state["exists"]:
        raise ConfigPathMissingError(f"目录不存在: {state['path']}")
    if not state["writable"]:
        raise ConfigValidationError(f"目录不可写: {state['path']}")
    return str(Path(str(state["path"])))


def _shown(detail: dict[str, Any], name: str) -> object:
    if name == "type_id":
        return ref(detail.get("type_label"), detail.get("type_key"))
    return detail.get(name)


def _validate_type(conn: sqlite3.Connection, type_id: int) -> str:
    row = conn.execute(
        "SELECT parent_id, key, label FROM resource_type WHERE id = ?", (type_id,)
    ).fetchone()
    if row is None or row["parent_id"] != models.CONFIG_TYPE_ROOT_ID:
        raise ConfigValidationError(f"目录类型必须是目录类型大类下的一级项: {type_id}")
    return ref(row["label"], row["key"])
