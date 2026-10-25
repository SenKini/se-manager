"""字典用例错误码。"""

from __future__ import annotations

from se_manager.core.errors import AppError


class DictNotFoundError(AppError):
    code = "dict_item_not_found"
    status_code = 404


class DictValidationError(AppError):
    code = "dict_invalid"
    status_code = 400


class DictBuiltinError(AppError):
    """内置项（种子数据）只能改标签。"""

    code = "dict_item_builtin"
    status_code = 400


class DictKeyConflictError(AppError):
    code = "dict_key_conflict"
    status_code = 409
