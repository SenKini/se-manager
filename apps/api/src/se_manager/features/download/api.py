"""下载记录 HTTP 接口：CRUD、统计、批量推进与可归档池（R-023 – R-026）。"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.download.application import commands, queries, transitions
from se_manager.features.download.application.errors import DownloadValidationError
from se_manager.features.download.domain import models

router = APIRouter(prefix="/downloads", tags=["downloads"])

SortField = Literal["url", "author", "type", "date", "status", "path"]
SortOrder = Literal["asc", "desc"]


class DownloadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str
    author: str | None = None
    type_id: int | None = None
    date: str | None = None
    unzip_code: str | None = None
    extraction_code: str | None = None
    remark: str | None = None
    path: str | None = None


class DownloadUpdate(BaseModel):
    """状态不在这里改：101→102 走 /downloads/promote，102→103 由归档写入。"""

    model_config = ConfigDict(extra="forbid")

    url: str | None = None
    author: str | None = None
    type_id: int | None = None
    date: str | None = None
    unzip_code: str | None = None
    extraction_code: str | None = None
    remark: str | None = None
    path: str | None = None


class IdsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


@router.get("")
def list_downloads(
    request: Request,
    keyword: str | None = None,
    status_id: int | None = None,
    type_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    sort_by: SortField | None = None,
    sort_order: SortOrder | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.list_records(
            conn,
            keyword=keyword,
            status_id=status_id,
            type_id=type_id,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            size=size,
        )


@router.get("/stats")
def download_stats(request: Request) -> dict[str, int]:
    with get_database(request).session() as conn:
        return queries.get_stats(conn)


@router.get("/archivable")
def list_archivable(request: Request) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.list_archivable(conn)


@router.get("/{record_id}")
def get_download(request: Request, record_id: int) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.get_detail(conn, record_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_download(request: Request, payload: DownloadCreate) -> dict[str, Any]:
    try:
        with get_database(request).transaction() as conn:
            return commands.create_download(conn, **payload.model_dump())
    except models.DownloadValidationError as error:
        raise DownloadValidationError(str(error)) from error


@router.patch("/{record_id}")
def update_download(request: Request, record_id: int, payload: DownloadUpdate) -> dict[str, Any]:
    try:
        with get_database(request).transaction() as conn:
            return commands.update_download(
                conn, record_id, **payload.model_dump(exclude_unset=True)
            )
    except models.DownloadValidationError as error:
        raise DownloadValidationError(str(error)) from error


@router.post("/delete")
def delete_downloads(request: Request, payload: IdsPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        return commands.delete_downloads(conn, payload.ids)


@router.post("/promote")
def promote_downloads(request: Request, payload: IdsPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        return transitions.promote_downloads(conn, payload.ids)


@router.post("/archive")
def archive_downloads(request: Request, payload: IdsPayload) -> dict[str, Any]:
    """手动把「待归档」的记录流转为「已归档」（不搬文件）。"""
    with get_database(request).transaction() as conn:
        return transitions.archive_downloads(conn, payload.ids)
