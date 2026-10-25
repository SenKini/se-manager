"""下载记录用例错误：以 AppError 形式映射为 HTTP 响应。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class DownloadNotFoundError(AppError):
    code = "download_not_found"
    status_code = 404

    def __init__(self, record_id: int) -> None:
        super().__init__(f"下载记录不存在: {record_id}")


class DownloadValidationError(AppError):
    code = "download_invalid"
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
