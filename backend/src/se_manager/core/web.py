"""Web 层共享依赖（FastAPI）：从应用状态取数据库等单例。"""

from __future__ import annotations

from fastapi import Request

from se_manager.core.db import Database


def get_database(request: Request) -> Database:
    """取应用启动时挂在 app.state 上的数据库实例，供各 feature 的路由复用。"""
    database: Database = request.app.state.database
    return database
