"""导入导出 HTTP 接口：模板、导出、预检、执行与归档清单表格（R-051 – R-055）。"""

from __future__ import annotations

import base64
import binascii
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.archive.domain import models as archive_models
from se_manager.features.impexp.application import (
    archive,
    error_sheet,
    exporting,
    importing,
    preflight,
)
from se_manager.features.impexp.application.errors import ImportInvalidError
from se_manager.features.impexp.domain import models

router = APIRouter(prefix="/impexp", tags=["impexp"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    mode: str = models.MODE_INCREMENTAL
    content: str = Field(min_length=1)


class ArchiveExportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[dict[str, Any]] = Field(
        min_length=1, max_length=archive_models.MAX_ITEMS
    )


class ContentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)


class AnnotateError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    row: int | None = Field(default=None, ge=1)
    message: str = Field(min_length=1)


class AnnotatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)
    errors: list[AnnotateError] = Field(min_length=1, max_length=20000)


@router.get("/template")
def download_template(request: Request, kind: str) -> Response:
    normalized = _sheet_kind(kind)
    with get_database(request).session() as conn:
        content, filename = exporting.template_file(conn, normalized)
    return _xlsx(content, filename)


@router.get("/export")
def export_objects(
    request: Request,
    kind: str,
    type_id: int | None = Query(None),
    keyword: str | None = Query(None),
    author_id: int | None = Query(None),
    correction_id: int | None = Query(None),
    status_id: int | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
) -> Response:
    normalized = _kind(kind)
    with get_database(request).session() as conn:
        content, filename = exporting.export_file(
            conn,
            normalized,
            type_id=type_id,
            keyword=keyword,
            author_id=author_id,
            correction_id=correction_id,
            status_id=status_id,
            date_from=date_from,
            date_to=date_to,
        )
    return _xlsx(content, filename)


@router.post("/preflight")
def run_preflight(request: Request, payload: ImportPayload) -> dict[str, Any]:
    kind = _kind(payload.kind)
    mode = _mode(payload.mode)
    content = _decode(payload.content)
    with get_database(request).session() as conn:
        try:
            parsed = preflight.parse(conn, kind, mode, content)
        except models.ImportFileError as error:
            raise ImportInvalidError(str(error)) from error
        except models.ImportValidationError as error:
            raise ImportInvalidError(str(error)) from error
        return parsed.report()


@router.post("/import")
def run_import(request: Request, payload: ImportPayload) -> dict[str, Any]:
    kind = _kind(payload.kind)
    mode = _mode(payload.mode)
    content = _decode(payload.content)
    try:
        return importing.execute(
            get_database(request),
            kind,
            mode,
            content,
            backup_base=str(get_database(request).path.parent),
        )
    except (models.ImportValidationError, models.ImportFileError) as error:
        raise ImportInvalidError(str(error)) from error


@router.post("/annotate")
def annotate_error_sheet(payload: AnnotatePayload) -> Response:
    """把预检/导入错误写回原 xlsx，修正后可直接重新拖入导入。"""
    content = _decode(payload.content)
    try:
        annotated = error_sheet.annotate(
            content, [item.model_dump() for item in payload.errors]
        )
    except models.ImportFileError as error:
        raise ImportInvalidError(str(error)) from error
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx(annotated, f"import_errors_{stamp}.xlsx")


@router.get("/archive/template")
def download_archive_template(request: Request) -> Response:
    with get_database(request).session() as conn:
        content, filename = exporting.template_file(conn, models.KIND_ARCHIVE)
    return _xlsx(content, filename)


@router.post("/archive/export")
def export_archive_list(request: Request, payload: ArchiveExportPayload) -> Response:
    with get_database(request).session() as conn:
        content, filename = archive.export_file(conn, payload.items)
    return _xlsx(content, filename)


@router.post("/archive/preflight")
def preflight_archive_list(request: Request, payload: ContentPayload) -> dict[str, Any]:
    content = _decode(payload.content)
    with get_database(request).session() as conn:
        try:
            return _archive_report(archive.parse(conn, content))
        except models.ImportFileError as error:
            raise ImportInvalidError(str(error)) from error
        except models.ImportValidationError as error:
            raise ImportInvalidError(str(error)) from error


@router.post("/archive/import")
def import_archive_list(request: Request, payload: ContentPayload) -> dict[str, Any]:
    content = _decode(payload.content)
    with get_database(request).session() as conn:
        try:
            result = archive.parse(conn, content)
        except models.ImportFileError as error:
            raise ImportInvalidError(str(error)) from error
        except models.ImportValidationError as error:
            raise ImportInvalidError(str(error)) from error
    if result["errors"]:
        first = result["errors"][0]
        raise ImportInvalidError(f"预检未通过，第 {first['row']} 行：{first['message']}")
    return result


def _archive_report(result: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in result.items() if key != "items"}


def _kind(raw: str) -> str:
    try:
        return models.normalize_kind(raw)
    except models.ImportValidationError as error:
        raise ImportInvalidError(str(error)) from error


def _sheet_kind(raw: str) -> str:
    try:
        return models.normalize_kind(raw, allowed=models.KINDS)
    except models.ImportValidationError as error:
        raise ImportInvalidError(str(error)) from error


def _mode(raw: str) -> str:
    try:
        return models.normalize_mode(raw)
    except models.ImportValidationError as error:
        raise ImportInvalidError(str(error)) from error


def _decode(raw: str) -> bytes:
    try:
        return base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ImportInvalidError("文件内容不是有效的 base64 编码") from error


def _xlsx(content: bytes, filename: str) -> Response:
    return Response(
        content=content,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
