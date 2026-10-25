"""目录配置 HTTP 接口：列表、统计、主目录、新增/编辑/批量删除与创建目录。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.db import Database
from se_manager.features.config.application import commands, queries

router = APIRouter(prefix="/configs", tags=["config"])


class CreateConfigPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    type_id: int
    is_main: bool = False


class UpdateConfigPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str | None = None
    type_id: int | None = None
    is_main: bool | None = None


class DeleteConfigsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


class PathPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str


@router.get("")
def list_configs(
    request: Request,
    keyword: str | None = None,
    type_id: int | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.list_page(conn, keyword=keyword, type_id=type_id, page=page, size=size)


@router.get("/stats")
def config_stats(request: Request) -> list[dict[str, Any]]:
    with _database(request).session() as conn:
        return queries.stats(conn)


@router.get("/main")
def main_dir(request: Request, type_id: int = Query(...)) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.main_dir(conn, type_id)


@router.get("/{config_id}")
def get_config(request: Request, config_id: int) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.get_detail(conn, config_id)


@router.post("/inspect-dir")
def inspect_dir(payload: PathPayload) -> dict[str, Any]:
    return commands.inspect_directory(payload.path)


@router.post("/ensure-dir")
def ensure_dir(payload: PathPayload) -> dict[str, Any]:
    return commands.ensure_directory(payload.path)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_config(request: Request, payload: CreateConfigPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.create_config(conn, **payload.model_dump())


@router.patch("/{config_id}")
def update_config(request: Request, config_id: int, payload: UpdateConfigPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.update_config(conn, config_id, **payload.model_dump(exclude_unset=True))


@router.post("/delete")
def delete_configs(request: Request, payload: DeleteConfigsPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.delete_configs(conn, payload.ids)


@router.post("/{config_id}/main")
def set_main(request: Request, config_id: int) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.set_main(conn, config_id)


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
