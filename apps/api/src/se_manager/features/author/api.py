"""作者 HTTP 接口：列表、统计、下拉、详情、删除预览与写操作。"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.author.application import commands, deletion, queries
from se_manager.features.author.application.errors import AuthorValidationError
from se_manager.features.author.domain import models

router = APIRouter(prefix="/authors", tags=["author"])

SortField = Literal["name", "favorite_status", "deadline", "remark"]
SortOrder = Literal["asc", "desc"]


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


class BatchAuthorPayload(BaseModel):
    """批量填写：未出现的字段不改。"""

    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)
    favorite_status_id: int | None = None
    deadline: str | None = None
    type_ids: list[int] | None = Field(default=None, max_length=20)


@router.get("")
def list_authors(
    request: Request,
    keyword: str | None = None,
    favorite_status_id: int | None = None,
    type_id: int | None = None,
    sort_by: SortField | None = None,
    sort_order: SortOrder | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.list_page(
            conn,
            keyword=keyword,
            favorite_status_id=favorite_status_id,
            type_id=type_id,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            size=size,
        )


@router.get("/stats")
def author_stats(request: Request) -> dict[str, int]:
    with get_database(request).session() as conn:
        return queries.stats(conn)


@router.get("/options")
def author_options(request: Request) -> list[dict[str, Any]]:
    with get_database(request).session() as conn:
        return queries.list_options(conn)


@router.get("/{author_id}/delete-preview")
def author_delete_preview(request: Request, author_id: int) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.delete_preview(conn, author_id)


@router.get("/{author_id}")
def get_author(request: Request, author_id: int) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.get_detail(conn, author_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_author(request: Request, payload: CreateAuthorPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        try:
            return commands.create_author(conn, **payload.model_dump())
        except models.AuthorValidationError as error:
            raise AuthorValidationError(str(error)) from error


@router.patch("/{author_id}")
def update_author(request: Request, author_id: int, payload: UpdateAuthorPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        try:
            return commands.update_author(conn, author_id, **payload.model_dump(exclude_unset=True))
        except models.AuthorValidationError as error:
            raise AuthorValidationError(str(error)) from error


@router.post("/batch")
def batch_update_authors(request: Request, payload: BatchAuthorPayload) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    ids = data.pop("ids")
    with get_database(request).transaction() as conn:
        try:
            return commands.batch_update_authors(conn, ids, **data)
        except models.AuthorValidationError as error:
            raise AuthorValidationError(str(error)) from error


@router.post("/delete")
def delete_authors(request: Request, payload: DeleteAuthorsPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        return deletion.delete_authors(conn, payload.ids)
