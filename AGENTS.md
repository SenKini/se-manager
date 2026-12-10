本地单机资源管理器（Python + Vue 3 + PyInstaller），发行形态是**单个 exe**（PyInstaller onefile + pywebview + WebView2 窗口），不是浏览器网站，中文路径可直接运行。前后端在同一个仓库里但彼此独立：`backend/` 是 Python 包，`frontend/` 是独立的 pnpm 项目，各自装依赖、各自启动，打包只走 Python 脚本。

## 目录

- `backend/`：FastAPI 后端（`backend/src/se_manager`，包名 `se-manager-api`），迁移脚本在 `backend/migrations`，虚拟环境 `backend/.venv/` 由 `scripts/setup_backend.py` 创建；
- `frontend/`：Vue 3 + Vite 前端，`src/`、`tests/`、`vite.config.ts` 全在自己目录内，`/api` 由 Vite 代理到后端；
- `packaging/pyinstaller/`：打包脚本（`build.py` 是唯一入口，直接调 `node` 跑 Vite，不经过 pnpm）；
- `scripts/`：仓库级工具（装依赖、feature 骨架）。

## 命令

| 场景 | 命令 |
| --- | --- |
| 安装后端（建 backend/.venv、可编辑安装） | `python scripts/setup_backend.py` |
| 启动后端（:8765，热重载） | `backend/.venv/Scripts/python -m se_manager.devserver` |
| 安装前端依赖 | `cd frontend && pnpm install` |
| 启动前端（:5173，代理 /api） | `cd frontend && pnpm dev` |
| 只跑后端测试 | `backend/.venv/Scripts/python -m pytest` |
| 只跑前端测试 | `cd frontend && pnpm test` |
| 构建前端 | `cd frontend && pnpm build` |
| 安装打包依赖 | `backend/.venv/Scripts/python -m pip install -e "backend[packaging]"` |
| 打包单文件 exe | `backend/.venv/Scripts/python packaging/pyinstaller/build.py`（产物 `build/pyinstaller/se-manager-<版本号>.exe`） |
| 免打包预览桌面窗口 | `cd frontend && pnpm build` 后 `backend/.venv/Scripts/python -m se_manager.desktop` |
| 新建 feature 骨架 | `backend/.venv/Scripts/python scripts/new_feature.py <name>` |

仓库当前没有门禁：ruff / mypy / import-linter / ESLint / Prettier / 体积预算都已移除，
只剩两套测试（pytest、Vitest）作为行为基准。

## 文档

- 打包与发行细节：`packaging/pyinstaller/README.md`。
