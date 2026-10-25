"""对账用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class ReconcileInvalidError(AppError):
    code = "reconcile_invalid"
    status_code = 400


class ReconcileJobNotFoundError(AppError):
    code = "reconcile_job_not_found"
    status_code = 404
