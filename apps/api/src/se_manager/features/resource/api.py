"""资源 HTTP 接口：只做参数/事务边界与 DTO，业务规则在 application。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict

from se_manager.core.db import Database
from se_manager.features.resource.application import commands, queries

router = APIRouter(prefix="/resources", tags=["resource"])


class ResourcePayload(BaseModel):
    """新增与编辑共用：未出现的字段不改，出现的空值清空。"""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    type_id: int | None = None
    alias: str | None = None
    cover_path: str | None = None
    author_id: int | None = None
    correction_id: int | None = None
    date: str | None = None
    file_path: str | None = None
    remark: str | None = None


@router.get("")
def list_resources(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    type_id: int | None = Query(None),
    keyword: str | None = Query(None),
) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.list_page(conn, type_id=type_id, keyword=keyword, page=page, size=size)


@router.get("/types")
def list_types(request: Request) -> list[dict[str, Any]]:
    with _database(request).session() as conn:
        return queries.list_types(conn)


@router.get("/field-definitions")
def list_field_definitions(request: Request, type_id: int = Query(...)) -> list[dict[str, Any]]:
    with _database(request).session() as conn:
        return queries.list_fields(conn, type_id)


@router.get("/{resource_id}")
def get_resource(request: Request, resource_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.get_detail(conn, resource_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_resource(request: Request, payload: ResourcePayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.create_resource(conn, **payload.model_dump(exclude_unset=True))


@router.patch("/{resource_id}")
def update_resource(request: Request, resource_id: int, payload: ResourcePayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.update_resource(conn, resource_id, **payload.model_dump(exclude_unset=True))


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
