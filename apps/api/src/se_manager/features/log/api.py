"""日志 HTTP 接口。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query, Request, Response

from se_manager.core.db import Database
from se_manager.core.xlsx import simple_sheet
from se_manager.features.log.application import queries

router = APIRouter(prefix="/logs", tags=["log"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("")
def list_logs(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    level: str | None = Query(None),
    keyword: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.list_page(
            conn,
            page=page,
            size=size,
            level=level,
            keyword=keyword,
            date_from=date_from,
            date_to=date_to,
        )


@router.get("/export")
def export_logs(
    request: Request,
    level: str | None = Query(None),
    keyword: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
) -> Response:
    """导出当前筛选结果；日志只追加、不提供编辑或删除接口（R-049）。"""
    with _database(request).session() as conn:
        rows = queries.export_rows(
            conn, level=level, keyword=keyword, date_from=date_from, date_to=date_to
        )
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        content=simple_sheet(
            "操作日志",
            ("时间", "级别", "内容"),
            [(row["time"], row["level"], row["content"]) for row in rows],
        ),
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="logs_{stamp}.xlsx"'},
    )


@router.get("/{log_id}")
def get_log(request: Request, log_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.get_detail(conn, log_id)


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
