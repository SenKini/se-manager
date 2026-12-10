本地单机资源管理器（Python + Vue 3 + PyInstaller），发行形态是**单个 exe**（PyInstaller onefile + pywebview + WebView2 窗口），不是浏览器网站，中文路径可直接运行。前端与后端在同一个 pnpm workspace 里，所有命令都从仓库根执行。

## 命令

| 场景 | 命令 |
| --- | --- |
| 安装前端依赖 | `pnpm install` |
| 安装后端（建 .venv、可编辑安装） | `pnpm run setup:backend` |
| 开发（后端 :8765 + 前端 :5173） | `pnpm dev` |
| 全量门禁（提交前必须绿） | `pnpm check` |
| 只跑后端测试 | `.venv/Scripts/python -m pytest`（Windows） |
| 只跑前端测试 | `pnpm --dir apps/web run test` |
| 构建前端 | `pnpm build:web` |
| 安装打包依赖 | `.venv/Scripts/python -m pip install -e "apps/api[packaging]"` |
| 打包单文件 exe | `pnpm run package`（产物 `build/pyinstaller/se-manager-<版本号>.exe`） |
| 免打包预览桌面窗口 | `pnpm build:web` 后 `.venv/Scripts/python -m se_manager.desktop` |
| 新建 feature 骨架 | `pnpm run new:feature -- <name>` |

`pnpm check` 覆盖 ruff、mypy（strict）、import-linter、单文件/单函数体积预算、pytest（`filterwarnings=error`）、前端 typecheck/ESLint/Prettier/Vitest。禁止用“跳过检查”的方式让门禁变绿。

## 文档

- 打包与发行细节：`packaging/pyinstaller/README.md`。
