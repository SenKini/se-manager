"""归档用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class ArchiveInvalidError(AppError):
    code = "archive_invalid"
    status_code = 400


class ArchiveSourceMissingError(AppError):
    code = "archive_source_missing"
    status_code = 400
