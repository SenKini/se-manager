"""归档 HTTP 接口：预检、来源清单、扫描范围、编号预览与执行（R-001 – R-013）。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.archive.application import commands, context, precheck, queries
from se_manager.features.archive.application.errors import ArchiveInvalidError
from se_manager.features.archive.domain import models
from se_manager.features.config.domain.models import DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE

router = APIRouter(prefix="/archive", tags=["archive"])


class ScanPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str


class PreviewItemPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type_id: int | None = None
    children: list[int | None] = Field(default_factory=list, max_length=models.MAX_CHILDREN)


class PreviewCodesPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type_ids: list[int | None] | None = None
    items: list[PreviewItemPayload] | None = None


class ExtraPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: int
    value: str | None = None


class ChildPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    alias: str | None = None
    date: str | None = None
    remark: str | None = None
    cover_path: str | None = None
    extras: list[ExtraPayload] = Field(default_factory=list, max_length=100)


class ItemPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    download_id: int | None = None
    path: str | None = None
    title: str | None = None
    type_id: int | None = None
    author_id: int | None = None
    correction_id: int | None = None
    alias: str | None = None
    date: str | None = None
    remark: str | None = None
    cover_path: str | None = None
    extras: list[ExtraPayload] = Field(default_factory=list, max_length=100)
    children: list[ChildPayload] = Field(default_factory=list, max_length=models.MAX_CHILDREN)


class ExecutePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    mode: str = models.MODE_INCREMENTAL
    items: list[ItemPayload] = Field(min_length=1, max_length=200)


@router.get("/preflight")
def preflight(request: Request) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return _map_errors(queries.preflight, conn)


@router.get("/downloads")
def list_downloads(request: Request) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return queries.list_downloads(conn)


@router.get("/subdirs")
def list_subdirs(request: Request, path: str | None = None) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return _map_errors(queries.list_subdirs, conn, path)


@router.post("/scan")
def scan(request: Request, payload: ScanPayload) -> dict[str, Any]:
    with get_database(request).session() as conn:
        return _map_errors(queries.scan_scope, conn, payload.path)


@router.post("/preview-codes")
def preview_codes(request: Request, payload: PreviewCodesPayload) -> dict[str, Any]:
    with get_database(request).session() as conn:
        items = None if payload.items is None else [item.model_dump() for item in payload.items]
        if items is None and not payload.type_ids:
            raise ArchiveInvalidError("缺少要预览的条目")
        return queries.preview_codes(conn, payload.type_ids, items)


@router.post("/precheck")
def precheck_execute(request: Request, payload: ExecutePayload) -> dict[str, Any]:
    """执行前预检：逐条结论 + 覆盖模式将删资源数与文件数，只读（R-019）。"""
    database = get_database(request)
    data_dir = context.require_main_dir(database, DIR_TYPE_RESOURCE, "数据目录", "无法归档")
    archive_dir = context.require_main_dir(database, DIR_TYPE_ARCHIVE, "归档目录", "无法扫描归档")
    inputs = [models.ArchiveItemInput.from_mapping(item.model_dump()) for item in payload.items]
    with database.session() as conn:
        return precheck.combine(
            conn,
            source=models.normalize_source(payload.source),
            mode=models.normalize_mode(payload.mode),
            items=inputs,
            data_dir=data_dir,
            archive_dir=archive_dir,
        )


@router.post("/execute")
def execute(request: Request, payload: ExecutePayload) -> dict[str, Any]:
    return _map_errors(
        commands.execute_batch,
        get_database(request),
        source=payload.source,
        mode=payload.mode,
        items=[item.model_dump() for item in payload.items],
    )


def _map_errors(func: Callable[..., dict[str, Any]], *args: Any, **kwargs: Any) -> dict[str, Any]:
    try:
        return func(*args, **kwargs)
    except ArchiveInvalidError:
        raise
    except models.ArchiveValidationError as error:
        raise ArchiveInvalidError(str(error)) from error
    except Exception as error:
        raise ArchiveInvalidError(str(error)) from error
