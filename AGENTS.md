本地单机资源管理器（Python + Vue 3 + PyInstaller），发行形态是**单个 exe**（PyInstaller onefile + pywebview + WebView2 窗口），不是浏览器网站，中文路径可直接运行。前后端在同一个仓库里但彼此独立：`backend/` 是 Python 包，`frontend/` 是独立的 pnpm 项目，打包只走 Python 脚本。

## 目录

- `backend/`：FastAPI 后端（`backend/src/se_manager`，包名 `se-manager-api`），迁移脚本在 `backend/migrations`；
- `frontend/`：Vue 3 + Vite 前端，`src/`、`tests/`、`vite.config.ts` 全在自己目录内，`/api` 由 Vite 代理到后端；
- `packaging/pyinstaller/`：打包脚本（`build.py` 是唯一入口，直接调 `node` 跑 Vite，不经过 pnpm）；
- `scripts/`：`setup_backend.py` 用本机 Python 把依赖装进仓库内 `.pysite/`，`py.py` 带这份依赖运行模块，`new_feature.py` 生成 feature 骨架。

## 命令

| 场景 | 命令 |
| --- | --- |
| 安装后端依赖（含 dev 与打包依赖，装到 `.pysite/`） | `python scripts/setup_backend.py` |
| 启动后端（:8765，热重载） | `python scripts/py.py se_manager.devserver` |
| 安装前端依赖 | `cd frontend && pnpm install` |
| 启动前端（:5173，代理 /api） | `cd frontend && pnpm dev` |
| 只跑后端测试 | `python scripts/py.py pytest` |
| 只跑前端测试 | `cd frontend && pnpm test` |
| 构建前端 | `cd frontend && pnpm build` |
| 打包单文件 exe | `python scripts/py.py packaging/pyinstaller/build.py`（产物 `build/pyinstaller/se-manager-<版本号>.exe`） |
| 免打包预览桌面窗口 | `cd frontend && pnpm build` 后 `python scripts/py.py se_manager.desktop` |
| 新建 feature 骨架 | `python scripts/py.py scripts/new_feature.py <name>` |

## 文档

- 打包与发行细节：`packaging/pyinstaller/README.md`。
