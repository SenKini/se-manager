"""日志用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class LogNotFoundError(AppError):
    code = "log_not_found"
    status_code = 404
