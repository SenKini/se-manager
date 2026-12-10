"""扩展字段 HTTP 接口：字段清单、按类型列表、新增/编辑/批量删除。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.field.application import commands, queries
from se_manager.features.field.application.errors import FieldValidationFailed
from se_manager.features.field.domain import models

router = APIRouter(prefix="/fields", tags=["field"])

RESOURCE_TYPE_ROOT_ID = 2


class CreateFieldPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type_id: int
    key: str
    label: str | None = None
    type: str = "text"
    sort_order: int | None = None


class UpdateFieldPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str | None = None
    label: str | None = None
    type: str | None = None
    sort_order: int | None = None


class DeleteFieldsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


@router.get("")
def list_fields(request: Request, type_id: int = Query(...)) -> list[dict[str, Any]]:
    with get_database(request).session() as conn:
        return queries.list_by_type(conn, type_id)


@router.get("/groups")
def list_groups(
    request: Request, root_id: int = Query(RESOURCE_TYPE_ROOT_ID)
) -> list[dict[str, Any]]:
    with get_database(request).session() as conn:
        return queries.list_groups(conn, root_id)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_field(request: Request, payload: CreateFieldPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        try:
            return commands.create_field(conn, **payload.model_dump())
        except models.FieldValidationError as error:
            raise FieldValidationFailed(str(error)) from error


@router.patch("/{field_id}")
def update_field(request: Request, field_id: int, payload: UpdateFieldPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        try:
            return commands.update_field(conn, field_id, **payload.model_dump(exclude_unset=True))
        except models.FieldValidationError as error:
            raise FieldValidationFailed(str(error)) from error


@router.post("/delete")
def delete_fields(request: Request, payload: DeleteFieldsPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        return commands.delete_fields(conn, payload.ids)
