"""作者 HTTP 接口：列表、统计、下拉、详情、删除预览与写操作。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.db import Database
from se_manager.features.author.application import commands, queries

router = APIRouter(prefix="/authors", tags=["author"])


class CreateAuthorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    favorite_status_id: int | None = None
    deadline: str | None = None
    remark: str | None = None
    type_ids: list[int] = Field(default_factory=list, max_length=20)


class UpdateAuthorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    favorite_status_id: int | None = None
    deadline: str | None = None
    remark: str | None = None
    type_ids: list[int] | None = Field(default=None, max_length=20)


class DeleteAuthorsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


@router.get("")
def list_authors(
    request: Request,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.list_page(
            conn,
            keyword=keyword,
            favorite_status_id=favorite_status_id,
            type_id=type_id,
            page=page,
            size=size,
        )


@router.get("/stats")
def author_stats(request: Request) -> dict[str, int]:
    with _database(request).session() as conn:
        return queries.stats(conn)


@router.get("/options")
def author_options(request: Request) -> list[dict[str, Any]]:
    with _database(request).session() as conn:
        return queries.list_options(conn)


@router.get("/{author_id}/delete-preview")
def author_delete_preview(request: Request, author_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.delete_preview(conn, author_id)


@router.get("/{author_id}")
def get_author(request: Request, author_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.get_detail(conn, author_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_author(request: Request, payload: CreateAuthorPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.create_author(conn, **payload.model_dump())


@router.patch("/{author_id}")
def update_author(request: Request, author_id: int, payload: UpdateAuthorPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.update_author(conn, author_id, **payload.model_dump(exclude_unset=True))


@router.post("/delete")
def delete_authors(request: Request, payload: DeleteAuthorsPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.delete_authors(conn, payload.ids)


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
