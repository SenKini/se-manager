"""FastAPI 应用工厂与静态站点挂载。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope

from se_manager.api.router import api_router
from se_manager.core.config import Settings
from se_manager.core.db import Database
from se_manager.core.errors import register_error_handlers
from se_manager.core.logging import configure_logging
from se_manager.core.version import __version__


class SpaStaticFiles(StaticFiles):
    """前端 history 路由回退：文件不存在时返回 index.html。"""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            # StaticFiles 对不存在的文件抛 404；前端 history 路由需要回退到 index.html。
            if exc.status_code == 404 and self.html:
                return await super().get_response("index.html", scope)
            raise


def create_app(settings: Settings | None = None, *, setup_logging: bool = True) -> FastAPI:
    """构建应用。

    setup_logging=False 表示调用方（桌面入口）已经配好日志，不要重置处理器，
    否则冻结态的落盘 FileHandler 会被覆盖掉。
    """
    resolved = settings or Settings()
    if setup_logging:
        configure_logging(resolved.log_level)

    database = Database(resolved.database_path, resolved.migrations_dir)
    database.initialize()

    app = FastAPI(
        title="SE Manager",
        version=__version__,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = resolved
    app.state.database = database

    register_error_handlers(app)
    app.include_router(api_router, prefix="/api")

    web_dist: Path = resolved.web_dist
    if web_dist.is_dir():
        app.mount("/", SpaStaticFiles(directory=web_dist, html=True), name="web")

    return app
