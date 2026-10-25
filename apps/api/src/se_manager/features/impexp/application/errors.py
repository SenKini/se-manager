"""导入导出用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class ImportInvalidError(AppError):
    code = "import_invalid"
    status_code = 400
