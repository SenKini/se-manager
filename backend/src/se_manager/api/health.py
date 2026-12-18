"""存活探针。"""

from __future__ import annotations

from fastapi import APIRouter

from se_manager.core.version import __version__

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}
