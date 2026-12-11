"""对账 HTTP 接口：启动只读检查、进度、取消、差异明细与导出（R-035 – R-038）。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from se_manager.core.web import get_database
from se_manager.core.xlsx import simple_sheet
from se_manager.features.config.application import queries as config_queries
from se_manager.features.reconcile.application import jobs
from se_manager.features.reconcile.application.errors import ReconcileInvalidError
from se_manager.features.reconcile.domain import models
from se_manager.features.reconcile.infrastructure import repository

router = APIRouter(prefix="/reconcile", tags=["reconcile"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DIFF_HEADERS: tuple[str, ...] = ("编号", "标题", "期望路径", "差异")


class StartPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dir_type_id: int
    type_ids: list[int] = Field(default_factory=list, max_length=200)


@router.post("/jobs", status_code=202)
def start_job(request: Request, payload: StartPayload) -> dict[str, Any]:
    try:
        scope = models.Scope.normalize(payload.dir_type_id, payload.type_ids)
    except models.ReconcileValidationError as error:
        raise ReconcileInvalidError(str(error)) from error
    database = get_database(request)
    with database.session() as conn:
        directory = config_queries.main_dir(conn, scope.dir_type_id)
        scope_payload = {
            **scope.to_dict(),
            "dir_type_label": _type_label(conn, scope.dir_type_id),
            "type_labels": repository.type_labels(conn, scope.type_ids),
        }
    root = Path(str(directory["path"]))
    if not root.is_dir():
        raise ReconcileInvalidError(f"主目录不存在: {root}")
    job = jobs.start(database, scope, root, scope_payload)
    return jobs.summary(job)


@router.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    return jobs.summary(jobs.get(job_id))


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict[str, Any]:
    return jobs.summary(jobs.cancel(job_id))


@router.get("/jobs/{job_id}/differences")
def list_differences(
    job_id: str,
    kind: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    try:
        normalized = models.normalize_kind_filter(kind)
    except models.ReconcileValidationError as error:
        raise ReconcileInvalidError(str(error)) from error
    return jobs.differences(job_id, normalized, offset, limit)


@router.get("/jobs/{job_id}/export")
def export_differences(job_id: str, kind: str) -> Response:
    try:
        normalized = models.normalize_kind_filter(kind)
    except models.ReconcileValidationError as error:
        raise ReconcileInvalidError(str(error)) from error
    items = jobs.export_items(job_id, normalized)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        content=simple_sheet(
            models.KIND_LABELS.get(normalized, normalized),
            DIFF_HEADERS,
            [
                (item.get("code"), item.get("title"), item.get("path"), item.get("reason"))
                for item in items
            ],
        ),
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="reconcile_{normalized}_{stamp}.xlsx"'
        },
    )


def _type_label(conn: Any, type_id: int) -> str:
    row = conn.execute("SELECT label FROM resource_type WHERE id = ?", (type_id,)).fetchone()
    return str(row["label"]) if row is not None else str(type_id)
