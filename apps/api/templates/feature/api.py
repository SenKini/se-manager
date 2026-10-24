"""{{name}} 的 HTTP 路由。"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/{{name}}", tags=["{{name}}"])
