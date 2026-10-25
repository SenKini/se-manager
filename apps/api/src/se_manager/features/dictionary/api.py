"""字典 HTTP 接口：树、下拉选项、字典项写与批量删。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.db import Database
from se_manager.features.dictionary.application import commands, queries

router = APIRouter(prefix="/dictionaries", tags=["dictionary"])


class CreateItemPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_id: int
    key: str | None = None
    value: str | None = None
    label: str


class UpdateItemPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str | None = None
    value: str | None = None
    label: str | None = None


class DeleteItemsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


@router.get("/tree")
def get_tree(request: Request) -> dict[str, Any]:
    with _database(request).session() as conn:
        return queries.tree(conn)


@router.get("/options")
def list_options(request: Request, root_id: int = Query(...)) -> list[dict[str, Any]]:
    with _database(request).session() as conn:
        return queries.list_options(conn, root_id)


@router.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(request: Request, payload: CreateItemPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.create_item(conn, **payload.model_dump())


@router.patch("/items/{item_id}")
def update_item(request: Request, item_id: int, payload: UpdateItemPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.update_item(conn, item_id, **payload.model_dump(exclude_unset=True))


@router.post("/items/delete")
def delete_items(request: Request, payload: DeleteItemsPayload) -> dict[str, Any]:
    with _database(request).transaction() as conn:
        return commands.delete_items(conn, payload.ids)


def _database(request: Request) -> Database:
    database: Database = request.app.state.database
    return database
