"""聚合所有路由；新 feature 的 router 在这里显式挂载。"""

from __future__ import annotations

from fastapi import APIRouter

from se_manager.api.files import router as files_router
from se_manager.api.health import router as health_router
from se_manager.features.archive.api import router as archive_router
from se_manager.features.author.api import router as author_router
from se_manager.features.backup.api import router as backup_router
from se_manager.features.config.api import router as config_router
from se_manager.features.dictionary.api import router as dictionary_router
from se_manager.features.download.api import router as download_router
from se_manager.features.field.api import router as field_router
from se_manager.features.impexp.api import router as impexp_router
from se_manager.features.log.api import router as log_router
from se_manager.features.reconcile.api import router as reconcile_router
from se_manager.features.resource.api import router as resource_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(archive_router)
api_router.include_router(resource_router)
api_router.include_router(author_router)
api_router.include_router(config_router)
api_router.include_router(dictionary_router)
api_router.include_router(download_router)
api_router.include_router(field_router)
api_router.include_router(log_router)
api_router.include_router(reconcile_router)
api_router.include_router(impexp_router)
api_router.include_router(backup_router)
api_router.include_router(files_router)
