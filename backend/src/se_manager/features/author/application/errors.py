"""作者用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class AuthorNotFoundError(AppError):
    code = "author_not_found"
    status_code = 404


class AuthorValidationError(AppError):
    code = "author_invalid"
    status_code = 400
