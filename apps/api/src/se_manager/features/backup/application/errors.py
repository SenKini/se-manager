"""备份相关错误。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class BackupFailedError(AppError):
    code = "backup_failed"
    status_code = 500


class BackupInvalidError(AppError):
    code = "backup_invalid"
    status_code = 400
