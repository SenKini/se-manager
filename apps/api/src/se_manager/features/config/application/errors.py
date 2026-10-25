"""目录配置用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class ConfigNotFoundError(AppError):
    code = "config_not_found"
    status_code = 404


class ConfigValidationError(AppError):
    code = "config_invalid"
    status_code = 400


class ConfigPathMissingError(AppError):
    """目录不存在：前端据此提示并调用创建目录接口（R-032）。"""

    code = "config_path_missing"
    status_code = 400


class MainDirMissingError(AppError):
    code = "config_main_missing"
    status_code = 400
