"""资源仓储与编号分配（T004）。"""

from __future__ import annotations

import sqlite3

from se_manager.core.db import Database
from se_manager.features.resource.application.codes import allocate_code
from se_manager.features.resource.infrastructure.repository import (
    insert_resource,
    list_resources,
)

COMIC = 201
AV = 204


def _create(
    conn: sqlite3.Connection, title: str, type_id: int | None = COMIC, **extra: object
) -> str:
    code = allocate_code(conn, type_id)
    insert_resource(conn, {"code": code, "title": title, "type_id": type_id, **extra})
    return code


def test_allocate_codes_increments(database: Database) -> None:
    with database.session() as conn:
        first = _create(conn, "第一本")
        second = _create(conn, "第二本")
        conn.commit()

    assert first == "COMIC_000001"
    assert second == "COMIC_000002"


def test_deleted_serial_is_not_reused(database: Database) -> None:
    with database.session() as conn:
        _create(conn, "第一本")
        second = _create(conn, "第二本")
        conn.execute("DELETE FROM resource WHERE code = ?", (second,))
        third = _create(conn, "第三本")
        conn.commit()

    assert third == "COMIC_000003"


def test_prefixes_are_independent(database: Database) -> None:
    with database.session() as conn:
        comic = _create(conn, "漫画", COMIC)
        video = _create(conn, "影片", AV)
        conn.commit()

    assert comic == "COMIC_000001"
    assert video == "AV_000001"


def test_first_allocation_compensates_existing_max(database: Database) -> None:
    with database.session() as conn:
        insert_resource(conn, {"code": "COMIC_000005", "title": "历史数据", "type_id": COMIC})
        code = _create(conn, "新数据")
        conn.commit()

    assert code == "COMIC_000006"


def test_allocate_falls_back_to_other_prefix(database: Database) -> None:
    with database.session() as conn:
        code = _create(conn, "无类型", type_id=None)
        conn.commit()

    assert code == "OTHER_000001"


def test_list_resources_pages_and_filters(database: Database) -> None:
    with database.session() as conn:
        _create(conn, "漫画一", COMIC, date="2026-01-01")
        _create(conn, "漫画二", COMIC, date="2026-02-01")
        _create(conn, "影片", AV, date="2026-03-01")
        conn.commit()

    with database.session() as conn:
        rows, total = list_resources(conn, page=1, size=2)
        comic_rows, comic_total = list_resources(conn, type_id=COMIC)
        keyword_rows, keyword_total = list_resources(conn, keyword="影片")
        conn.rollback()

    assert total == 3
    assert len(rows) == 2
    assert rows[0]["title"] == "影片"
    assert comic_total == 2
    assert {row["code"] for row in comic_rows} == {"COMIC_000001", "COMIC_000002"}
    assert keyword_total == 1
    assert keyword_rows[0]["author_name"] is None


def test_list_resources_skips_children(database: Database) -> None:
    with database.session() as conn:
        parent_code = _create(conn, "父资源")
        parent_id = int(
            conn.execute("SELECT id FROM resource WHERE code = ?", (parent_code,)).fetchone()[0]
        )
        insert_resource(
            conn,
            {
                "code": "COMIC_000099",
                "title": "子资源",
                "type_id": 606,
                "parent_id": parent_id,
                "level": 1,
            },
        )
        conn.commit()

    with database.session() as conn:
        rows, total = list_resources(conn)
        conn.rollback()

    assert total == 1
    assert rows[0]["title"] == "父资源"
