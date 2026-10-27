"""资源用例的错误码：稳定 code 供前端判定，message 面向用户。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from se_manager.core.errors import AppError

CODE_CONFLICT_CODE = "resource_code_conflict"


class ValidationError(AppError):
    code = "invalid_request"
    status_code = 400


class ResourceNotFoundError(AppError):
    code = "resource_not_found"
    status_code = 404


class CodeConflictError(AppError):
    """编号被占用：`code` 全局唯一，重复写入是冲突而不是服务端错误。"""

    code = CODE_CONFLICT_CODE
    status_code = 409


@contextmanager
def translate_conflicts(code: str) -> Iterator[None]:
    """把唯一索引抛出的 IntegrityError 翻成 409，其它约束错误原样上抛。"""
    try:
        yield
    except sqlite3.IntegrityError as exc:
        if "resource.code" not in str(exc):
            raise
        raise CodeConflictError(f"编号已存在：{code}") from exc
