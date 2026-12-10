"""资源 HTTP 接口：只做参数/事务边界与 DTO，业务规则在 application。"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.resource.application import commands, covers, deletion, opening, queries

router = APIRouter(prefix="/resources", tags=["resource"])


SortField = Literal["code", "title", "type", "author", "correction", "date"]
SortOrder = Literal["asc", "desc"]


class ListQuery(BaseModel):
    """资源列表与二级资源列表共用：筛选、排序、分页口径完全一致，只是范围不同。"""

    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=200)
    type_id: int | None = None
    keyword: str | None = None
    author_id: int | None = None
    correction_id: int | None = None
    date_from: str | None = None
    date_to: str | None = None
    sort_by: SortField | None = None
    sort_order: SortOrder | None = None


class ExtraPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: int
    value: str | None = None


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
    extras: list[ExtraPayload] | None = None
    parent_id: int | None = None


class IdsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)


class BatchFillPayload(BaseModel):
    """批量填写：未出现的字段不改，出现的空值清空。"""

    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)
    title: str | None = None
    alias: str | None = None
    remark: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    date: str | None = None


class CoverBatchPayload(BaseModel):
    """批量分配封面：只接受两种查找方式。"""

    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=200)
    mode: Literal["same_name", "first_in_dir"]


@router.get("")
def list_resources(request: Request, query: Annotated[ListQuery, Query()]) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.list_page(conn, **query.model_dump())


@router.get("/{resource_id}")
def get_resource(request: Request, resource_id: int) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.get_detail(conn, resource_id)


@router.get("/{resource_id}/cover")
def get_cover(request: Request, resource_id: int) -> FileResponse:
    """封面图：不缓存，改完封面刷新卡片就能看到新图（R-024）。"""
    with get_database(request).session() as conn:
        path, media_type = queries.cover_file(conn, resource_id)
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "no-cache"})


@router.get("/{resource_id}/children")
def list_children(
    request: Request, resource_id: int, query: Annotated[ListQuery, Query()]
) -> dict[str, Any]:
    """二级条目列表：参数与一级列表同一套，只是范围收敛到该父级。"""
    with get_database(request).session() as conn:
        queries.ensure_parent_exists(conn, resource_id)
        return queries.list_page(conn, parent_id=resource_id, **query.model_dump())


@router.post("", status_code=status.HTTP_201_CREATED)
def create_resource(request: Request, payload: ResourcePayload) -> dict[str, Any]:
    """手动新增：带文件路径时把文件搬进资源主目录，文件名按编号重命名。"""
    with get_database(request).transaction() as conn:
        return commands.create_resource(
            conn, **payload.model_dump(exclude_unset=True), move_file=True
        )


@router.post("/batch")
def batch_update_resources(request: Request, payload: BatchFillPayload) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    ids = data.pop("ids")
    with get_database(request).transaction() as conn:
        return commands.batch_update_resources(conn, ids, **data)


@router.post("/covers")
def assign_covers(request: Request, payload: CoverBatchPayload) -> dict[str, Any]:
    """按文件路径批量查图并写入 cover_path；查不到的逐条返回原因。"""
    with get_database(request).transaction() as conn:
        return covers.assign_covers(conn, payload.ids, payload.mode)


@router.post("/{resource_id}/open")
def open_resource(request: Request, resource_id: int) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return opening.open_resource(conn, resource_id)


@router.post("/delete")
def delete_resources(request: Request, payload: IdsPayload) -> dict[str, Any]:
    with get_database(request).transaction() as conn:
        return deletion.delete_resources(conn, payload.ids)


@router.patch("/{resource_id}")
def update_resource(request: Request, resource_id: int, payload: ResourcePayload) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    data.pop("parent_id", None)
    with get_database(request).transaction() as conn:
        return commands.update_resource(conn, resource_id, **data)
