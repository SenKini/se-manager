"""备份 HTTP 接口：列出现有备份与立即备份（迭代计划第 3 条）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, status

from se_manager.core.web import get_database
from se_manager.features.backup.application import commands

router = APIRouter(prefix="/backups", tags=["backups"])


@router.get("")
def list_backups(request: Request) -> dict[str, Any]:
    return commands.list_backups(get_database(request))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_backup(request: Request) -> dict[str, Any]:
    return commands.create_backup(get_database(request))
