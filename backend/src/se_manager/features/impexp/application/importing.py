"""导入执行：预检通过后整批单事务写入，覆盖模式先备份（R-053 / R-054）。"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from se_manager.core.db import Database
from se_manager.core.errors import AppError
from se_manager.core.logfmt import entry, field
from se_manager.features.author.application import commands as author_commands
from se_manager.features.author.application import deletion as author_deletion
from se_manager.features.download.application import commands as download_commands
from se_manager.features.download.application import queries as download_queries
from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.application import preflight
from se_manager.features.impexp.application.errors import ImportInvalidError
from se_manager.features.impexp.application.parsed import Parsed, ParsedRow
from se_manager.features.impexp.domain import models
from se_manager.core.logstore import write_log
from se_manager.features.resource.application import commands as resource_commands
from se_manager.features.resource.application import deletion as resource_deletion
from se_manager.features.resource.application import queries as resource_queries


def execute(
    database: Database,
    kind: str,
    mode: str,
    content: bytes,
    *,
    backup_base: str,
) -> dict[str, Any]:
    """预检 → （覆盖时备份）→ 单事务写入；任何异常整体回滚。"""
    with database.session() as conn:
        parsed = preflight.parse(conn, kind, mode, content)
    if parsed.errors:
        raise models.ImportValidationError("预检未通过，" + _first_error(parsed))
    backup: str | None = None
    if mode == models.MODE_OVERWRITE:
        with database.session() as conn:
            backup = _backup(conn, kind, backup_base)
    try:
        with database.transaction() as conn:
            result = _WRITERS[kind](conn, parsed)
            write_log(
                conn,
                content=entry(
                    f"导入{models.KIND_LABELS[kind]}：{models.MODE_LABELS[mode]}",
                    after=[
                        field("新增", f"{result['created']} 条"),
                        field("更新", f"{result['updated']} 条"),
                        field("删除", f"{result['deleted']} 条"),
                        *([field("备份文件", backup)] if backup else []),
                    ],
                ),
            )
    except (AppError, models.ImportValidationError, sqlite3.IntegrityError) as error:
        # 写失败要告诉用户「回滚前已经留了备份」，否则覆盖导入的现场无从追查（R-035）。
        raise ImportInvalidError(f"写入失败：{error}", details={"backup": backup}) from error
    return {**parsed.report(), **result, "backup": backup}


def _import_resources(conn: sqlite3.Connection, parsed: Parsed) -> dict[str, int]:
    ids = {code: int(row["id"]) for code, row in resource_queries.code_index(conn).items()}
    file_codes = {row.data["code"] for row in parsed.rows if row.data.get("code")}
    touched: set[int] = set()
    created = updated = 0
    pending = list(parsed.rows)
    while pending:
        rest: list[ParsedRow] = []
        for row in pending:
            parent_code = row.data.get("parent_code")
            if parent_code and parent_code not in ids:
                rest.append(row)
                continue
            parent_id = ids.get(parent_code) if parent_code else None
            payload = {key: value for key, value in row.data.items() if key != "parent_code"}
            code = payload.pop("code", None)
            if code and code in ids:
                resource_commands.update_resource(conn, ids[code], **payload, extras=row.extras)
                updated += 1
            else:
                detail = resource_commands.create_resource(
                    conn,
                    code=code,
                    parent_id=parent_id,
                    extras=cast("list[Mapping[str, Any]]", row.extras),
                    **payload,
                )
                ids[str(detail["code"])] = int(detail["id"])
                touched.add(int(detail["id"]))
                created += 1
        if len(rest) == len(pending):
            codes = "、".join(str(row.data.get("parent_code")) for row in rest)
            raise models.ImportValidationError(f"父资源编号无法解析：{codes}")
        pending = rest
    deleted = 0
    if parsed.mode == models.MODE_OVERWRITE:
        deleted = _delete_stale_resources(conn, ids, file_codes, touched)
    return {"created": created, "updated": updated, "deleted": deleted}


def _delete_stale_resources(
    conn: sqlite3.Connection,
    ids: dict[str, int],
    file_codes: set[str],
    touched: set[int],
) -> int:
    all_rows = {
        int(item["id"]): item for item in resource_queries.code_index(conn).values()
    }
    stale = {
        resource_id
        for code, resource_id in ids.items()
        if code not in file_codes and resource_id not in touched
    }
    if not stale:
        return 0
    # 文件里只有子行时，父级虽不在文件里也不能删：删父会级联删掉保留的子行。
    protected = {resource_id for resource_id in all_rows if resource_id not in stale}
    for resource_id in list(protected):
        parent = all_rows.get(resource_id, {}).get("parent_id")
        while parent is not None:
            parent_id = int(parent)
            if parent_id in protected or parent_id not in all_rows:
                break
            protected.add(parent_id)
            parent = all_rows[parent_id].get("parent_id")
    removable = [
        resource_id
        for resource_id in stale
        if resource_id not in protected
        and (
            all_rows[resource_id].get("parent_id") is None
            or int(all_rows[resource_id]["parent_id"]) not in stale
            or int(all_rows[resource_id]["parent_id"]) in protected
        )
    ]
    # 导入覆盖不搬动磁盘文件，删库时也不能删文件（需求 m05291 第 1 条）。
    result = resource_deletion.delete_resources(conn, sorted(removable), delete_files=False)
    return len(result["deleted"]) + len(result["cascaded"])


def _import_downloads(conn: sqlite3.Connection, parsed: Parsed) -> dict[str, int]:
    existing = {str(item["url"]): int(item["id"]) for item in download_queries.export_rows(conn)}
    file_urls = {str(row.data["url"]) for row in parsed.rows}
    created = updated = 0
    for row in parsed.rows:
        payload = dict(row.data)
        url = payload.pop("url")
        status_id = payload.pop("download_status_id", None)
        record_id = existing.get(str(url))
        if record_id is not None:
            # 状态留空表示沿用库中状态；新建时留空落为「未下载」。
            changed = {**payload, **({"download_status_id": status_id} if status_id else {})}
            download_commands.update_download(conn, record_id, url=url, **changed)
            updated += 1
        else:
            download_commands.create_download(
                conn, url=url, download_status_id=status_id, **payload
            )
            created += 1
    deleted = 0
    if parsed.mode == models.MODE_OVERWRITE:
        stale = [record_id for url, record_id in existing.items() if url not in file_urls]
        if stale:
            deleted = len(download_commands.delete_downloads(conn, stale)["deleted"])
    return {"created": created, "updated": updated, "deleted": deleted}


def _import_authors(conn: sqlite3.Connection, parsed: Parsed) -> dict[str, int]:
    lookup = lookup_module.build(conn)
    existing = dict(lookup.authors.by_label)
    file_names = {str(row.data["name"]) for row in parsed.rows}
    created = updated = 0
    for row in parsed.rows:
        payload = dict(row.data)
        name = payload.pop("name")
        author_id = existing.get(str(name))
        if author_id is not None:
            author_commands.update_author(conn, author_id, name=name, **payload)
            updated += 1
        else:
            author_commands.create_author(conn, name=name, **payload)
            created += 1
    deleted = 0
    if parsed.mode == models.MODE_OVERWRITE:
        stale = [author_id for name, author_id in existing.items() if name not in file_names]
        if stale:
            deleted = len(author_deletion.delete_authors(conn, stale)["deleted"])
    return {"created": created, "updated": updated, "deleted": deleted}


def _backup(conn: sqlite3.Connection, kind: str, backup_base: str) -> str:
    target_dir = Path(lookup_module.backup_dir(conn, backup_base))
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = target_dir / f"import_{kind}_{stamp}.db"
    suffix = 1
    while target.exists():
        target = target_dir / f"import_{kind}_{stamp}_{suffix}.db"
        suffix += 1
    conn.execute("VACUUM INTO ?", (str(target),))
    return str(target)


def _first_error(parsed: Parsed) -> str:
    first = parsed.errors[0]
    return f"第 {first['row']} 行：{first['message']}"


_WRITERS = {
    models.KIND_RESOURCE: _import_resources,
    models.KIND_DOWNLOAD: _import_downloads,
    models.KIND_AUTHOR: _import_authors,
}
