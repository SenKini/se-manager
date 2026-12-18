"""SE Manager 后端公开 API。

跨包只允许从这里导入；内部模块路径不是契约。
"""

from se_manager.app import create_app
from se_manager.core.config import Settings
from se_manager.core.version import __version__

__all__ = ["Settings", "__version__", "create_app"]
