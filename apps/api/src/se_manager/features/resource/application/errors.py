"""资源用例的错误码：稳定 code 供前端判定，message 面向用户。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class ValidationError(AppError):
    code = "invalid_request"
    status_code = 400


class ResourceNotFoundError(AppError):
    code = "resource_not_found"
    status_code = 404
