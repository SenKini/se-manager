"""导入导出 HTTP 接口：模板、导出、预检与执行（R-051 – R-055）。"""

from __future__ import annotations

import base64
import binascii
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.features.impexp.application import exporting, importing, preflight
from se_manager.features.impexp.application.errors import ImportInvalidError
from se_manager.features.impexp.domain import models

router = APIRouter(prefix="/impexp", tags=["impexp"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    mode: str = models.MODE_INCREMENTAL
    content: str = Field(min_length=1)


@router.get("/template")
def download_template(kind: str) -> Response:
    normalized = _kind(kind)
    content, filename = exporting.template_file(normalized)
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


def _kind(raw: str) -> str:
    try:
        return models.normalize_kind(raw)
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
