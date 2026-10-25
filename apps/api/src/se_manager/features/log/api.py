"""日志 HTTP 接口。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request

from se_manager.core.db import Database
from se_manager.features.log.application import queries

router = APIRouter(prefix="/logs", tags=["log"])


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


@router.get("/{log_id}")
def get_log(request: Request, log_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.get_detail(conn, log_id)


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
