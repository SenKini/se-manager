"""对账任务：后台线程、进度、取消与结果保留（R-038）。

任务结果只存在内存里，进程重启即清空；对账本身不写数据库。
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from se_manager.core.db import Database
from se_manager.features.reconcile.application import queries
from se_manager.features.reconcile.application.errors import ReconcileJobNotFoundError
from se_manager.features.reconcile.domain import models

MAX_JOBS = 20


@dataclass(slots=True)
class ReconcileJob:
    job_id: str
    scope: models.Scope
    root: str
    scope_payload: dict[str, Any]
    status: str = models.STATUS_RUNNING
    started_at: str = field(default_factory=lambda: _now())
    finished_at: str | None = None
    started_monotonic: float = field(default_factory=time.monotonic)
    elapsed_seconds: float = 0.0
    scanned: int = 0
    total: int = 0
    current: str | None = None
    skipped_dirs: list[str] = field(default_factory=list)
    diffs: dict[str, list[dict[str, Any]]] = field(
        default_factory=lambda: {kind: [] for kind in models.KINDS}
    )
    error: str | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)


_lock = threading.Lock()
_jobs: dict[str, ReconcileJob] = {}
_order: list[str] = []


def start(
    database: Database,
    scope: models.Scope,
    root: Path,
    scope_payload: dict[str, Any],
) -> ReconcileJob:
    job = ReconcileJob(
        job_id=uuid.uuid4().hex[:12],
        scope=scope,
        root=str(root),
        scope_payload={**scope_payload, "root": str(root)},
    )
    with _lock:
        _jobs[job.job_id] = job
        _order.append(job.job_id)
        _trim_locked()
    thread = threading.Thread(
        target=_run,
        args=(database, job),
        name=f"se-manager-reconcile-{job.job_id}",
        daemon=True,
    )
    thread.start()
    return job


def get(job: str) -> ReconcileJob:
    with _lock:
        found = _jobs.get(job)
    if found is None:
        raise ReconcileJobNotFoundError(f"对账任务不存在: {job}")
    return found


def cancel(job: str) -> ReconcileJob:
    found = get(job)
    found.cancel_event.set()
    return found


def summary(job: ReconcileJob) -> dict[str, Any]:
    with _lock:
        counts = {kind: len(items) for kind, items in job.diffs.items()}
        scanned = job.scanned
        total = job.total
        current = job.current
        status = job.status
        elapsed = job.elapsed_seconds
        if status == models.STATUS_RUNNING:
            elapsed = time.monotonic() - job.started_monotonic
    return {
        "job_id": job.job_id,
        "status": status,
        "scope": job.scope_payload,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "elapsed_seconds": round(elapsed, 1),
        "scanned": scanned,
        "total": total,
        "current": current,
        "counts": counts,
        "total_diffs": sum(counts.values()),
        "skipped_dirs": list(job.skipped_dirs),
        "error": job.error,
    }


def differences(job: str, kind: str, offset: int, limit: int) -> dict[str, Any]:
    found = get(job)
    with _lock:
        if kind == models.KIND_ALL:
            items = [item for name in models.KINDS for item in found.diffs.get(name, [])]
        else:
            items = list(found.diffs.get(kind, []))
    window = items[offset : offset + limit]
    return {
        "kind": kind,
        "kind_label": models.KIND_LABELS[kind],
        "items": window,
        "total": len(items),
        "offset": offset,
        "limit": limit,
    }


def export_items(job: str, kind: str) -> list[dict[str, Any]]:
    found = get(job)
    with _lock:
        if kind == models.KIND_ALL:
            return [item for name in models.KINDS for item in found.diffs.get(name, [])]
        return list(found.diffs.get(kind, []))


def _run(database: Database, job: ReconcileJob) -> None:
    try:
        with database.session() as conn:
            result = queries.collect(
                conn,
                Path(job.root),
                job.scope,
                on_progress=lambda scanned, current: _progress(job, scanned, current),
                is_cancelled=job.cancel_event.is_set,
            )
        with _lock:
            job.diffs = result["diffs"]
            job.scanned = int(result["scanned"])
            job.total = int(result["scanned"])
            job.skipped_dirs = list(result["skipped_dirs"])
            job.status = models.STATUS_CANCELLED if result["cancelled"] else models.STATUS_DONE
    except Exception as error:  # 任务失败要把原因带给前端
        with _lock:
            job.status = models.STATUS_FAILED
            job.error = str(error)
    finally:
        with _lock:
            job.current = None
            job.finished_at = _now()
            job.elapsed_seconds = round(time.monotonic() - job.started_monotonic, 1)


def _progress(job: ReconcileJob, scanned: int, current: str) -> None:
    with _lock:
        job.scanned = scanned
        job.current = current


def _trim_locked() -> None:
    while len(_order) > MAX_JOBS:
        oldest = _order[0]
        candidate = _jobs.get(oldest)
        if candidate is not None and candidate.status == models.STATUS_RUNNING:
            break
        _order.pop(0)
        _jobs.pop(oldest, None)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
