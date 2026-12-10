"""字段业务错误。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class FieldNotFoundError(AppError):
    code = "field_not_found"
    status_code = 404


class FieldValidationFailed(AppError):
    code = "field_invalid"
    status_code = 400


class FieldKeyConflictError(AppError):
    code = "field_key_conflict"
    status_code = 409


class FieldTypeConflictError(AppError):
    """改类型时存量值无法按新类型解析（R-044），details.conflicts 给出资源清单。"""

    code = "field_type_conflict"
    status_code = 409
