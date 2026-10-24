"""进程入口：本地启动 HTTP 服务。"""

from __future__ import annotations

import uvicorn

from se_manager.app import create_app
from se_manager.core.config import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings)
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        loop="asyncio",
        http="h11",
    )


if __name__ == "__main__":
    main()
