# se-manager

本地单机资源管理器：Python 后端（FastAPI + SQLite）+ Vue 3 前端，最终用 Nuitka 打成**单个 exe**，
双击即打开原生桌面窗口（pywebview + 系统 WebView2），数据只落本机，中文路径可直接运行。

## 技术栈

| 层 | 选型 |
| --- | --- |
| 后端 | Python 3.12 / 3.13、FastAPI、Pydantic v2、uvicorn、SQLite（标准库 sqlite3） |
| 前端 | Vue 3、TypeScript、Vite、Pinia、Vue Router、Element Plus、Vitest |
| 打包 | Nuitka `--onefile` + pywebview（WebView2 渲染窗口，无需浏览器） |
| 工程 | pnpm workspace、ruff、mypy、pytest、import-linter、ESLint、Prettier |

## 目录结构

```text
apps/api/                 后端 Python 包 se_manager、迁移与 pytest
apps/web/                 前端 Vite 工程
packaging/nuitka/         打包入口与单文件发行说明
scripts/                  门禁、体积预算、脚手架、退化看板
docs/                     ADR 与工程健康基线
```

## 环境要求

- Python 3.12 或 3.13（`>=3.12,<3.14`；Nuitka 与 mypy 对更新的版本支持滞后）
- Node.js `>=22.12`、pnpm 11（`corepack enable` 或独立安装）
- Windows 打包需要 MSVC（Visual Studio Build Tools 的“使用 C++ 的桌面开发”）
- 不需要 `make`：所有命令都经由 pnpm script 或 Python 脚本

## 快速开始

```bash
pnpm install             # 安装前端依赖（workspace 根执行）
pnpm run setup:backend   # 创建 .venv 并安装后端依赖 + 本包（可重复执行）
pnpm dev                 # 开发态：后端 :8765 + 前端 :5173（浏览器里调试，/api 已代理）
```

开发态在浏览器里调；要看桌面窗口形态时先 `pnpm build:web`，再
`.venv/Scripts/python -m se_manager.desktop`（加 `--serve` 只起服务，默认 :8765）。

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `pnpm check` | 全量门禁：ruff format/check → mypy → import-linter → 体积预算 → pytest → 前端 typecheck/lint/format/test |
| `pnpm dev` | 开发双进程（后端 reload + Vite HMR） |
| `pnpm build:web` | 构建前端到 `apps/web/dist` |
| `pnpm run new:feature -- <name>` | 按模板生成同名前后端 feature 骨架（`--only api\|web`） |
| `pnpm run package` | 构建前端 + Nuitka onefile，产物为 `build/nuitka/se-manager-<版本号>.exe` 单文件 |
| `.venv/Scripts/python -m pytest` | 后端测试（Linux/macOS 用 `.venv/bin/python`） |
| `pnpm --dir apps/web run test` | 前端 Vitest |

## 后端分层

依赖方向固定为 `api → features → core`，由 import-linter 在门禁里强制：`domain` 不依赖 FastAPI、
数据库与其它 feature 的 infrastructure，`core` 不含业务概念，`api` 只做聚合与横切端点。
单文件 ≤300 行、单函数 ≤50 行（`scripts/check_size.py` 与 ESLint `max-lines`）。
分层细则见 [ADR 0001](docs/adr/0001-monorepo-and-feature-slicing.md)。

## 配置

环境变量前缀 `SE_MANAGER_`，也可复制 `.env.example` 为 `.env`：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SE_MANAGER_HOST` | `127.0.0.1` | 监听地址（默认只监听本机回环） |
| `SE_MANAGER_PORT` | `8765` | `--serve` 与开发服务的端口；窗口模式自动挑空闲端口 |
| `SE_MANAGER_LOG_LEVEL` | `INFO` | 日志级别 |
| `SE_MANAGER_DATA_DIR` | 打包后为 exe 所在目录；开发时为仓库内 `build/data` | 数据库所在目录 |
| `SE_MANAGER_WEB_DIST` | 打包目录或仓库内 `apps/web/dist` | 前端静态文件 |
| `SE_MANAGER_MIGRATIONS_DIR` | 打包目录或仓库内 `apps/api/migrations` | 迁移 SQL 目录 |

数据库文件为 `<DATA_DIR>/se-manager.db`，首次启动自动建库并执行迁移；连接统一开启
`PRAGMA foreign_keys=ON` 与 WAL。日志只写数据库，不落日志文件。

## 迁移

基础迁移 `0001_schema.sql`、`0002_seed.sql` 按文件名执行一次并记入 `schema_migration`；
其余改动全部写进 `incremental.sql`，每次启动完整重跑、不记版本，因此必须幂等。
已发布的迁移只追加、不修改。细节与后果见 [ADR 0002](docs/adr/0002-sqlite-migrations.md)。

## 打包

先装打包依赖（Nuitka 只发 sdist，安装比常规依赖慢），再执行：

```bash
.venv/Scripts/python -m pip install -e "apps/api[packaging]"
pnpm run package
```

产物是单个 `build/nuitka/se-manager-<版本号>.exe`；数据库写在 exe 同目录，移动时把 exe 与
`se-manager.db` 一起拷走。`--serve` 可只起服务便于排查。
如果双击没有任何反应，先对 exe 执行 `icacls "<exe>" /setintegritylevel Medium` 再试：带低完整性标签的目录
构建出的 exe 无法写 `%TEMP%`，解包会静默失败。打包脚本现在会在进程或产物标签不合格时直接中断并提示修复命令。
构建前置条件、解包缓存、中文路径与已知限制见 [packaging/nuitka/README.md](packaging/nuitka/README.md)。

## 相关文档

- 架构决策：[docs/adr/](docs/adr/)
- 工程健康基线：[docs/health/baseline.md](docs/health/baseline.md)
- 给 AI/协作者的硬约束：[`AGENTS.md`](AGENTS.md)
