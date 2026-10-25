# se-manager

本地单机资源管理器：Python 后端（FastAPI + SQLite）+ Vue 3 前端，最终用 Nuitka 打成**单个 exe**，
双击即打开原生桌面窗口（pywebview + 系统 WebView2），数据只落本机。

当前仓库已实现计划内 7 个里程碑（资源、字典与扩展字段、作者与目录配置、下载记录、归档、对账、
导入导出与日志），并完成一轮功能迭代（删除资源同步删文件、归档增量/覆盖、数据库备份、筛选与响应式）。
进度与后续计划见 [`docs/plan/progress.md`](docs/plan/progress.md)。

## 技术栈

| 层 | 选型 |
| --- | --- |
| 后端 | Python 3.12 / 3.13、FastAPI、Pydantic v2、uvicorn、SQLite（标准库 sqlite3） |
| 前端 | Vue 3、TypeScript、Vite、Pinia、Vue Router、Element Plus、Vitest |
| 打包 | Nuitka `--onefile` + pywebview（WebView2 渲染窗口，无需浏览器） |
| 工程 | pnpm workspace、ruff、mypy、pytest、import-linter、ESLint、Prettier |

## 目录结构

```text
apps/
  api/                     后端 Python 包 se_manager（可编辑安装）
    src/se_manager/
      api/                 路由聚合与跨 feature 的端点（如 /health）
      core/                配置、路径、数据库、迁移、错误、日志
      features/            按业务特性分片，每个 feature 自带 domain/application/infrastructure/api
    migrations/            SQL：0001_schema.sql + 0002_seed.sql 基础迁移，incremental.sql 每次启动重跑
    tests/                 pytest
    templates/feature/     新 feature 的后端模板
  web/                     前端（Vite 工程）
    src/
      api/                 fetch 客户端与统一错误类型
      router/              路由表
      stores/              Pinia
      styles/              设计令牌、Element Plus 主题映射与布局样式
      views/               页面
      features/            与后端 feature 对应的前端分片（由模板生成）
    templates/feature/     新 feature 的前端模板
packaging/nuitka/          打包入口（launcher.py / build.py）
scripts/                   门禁、体积预算、脚手架、退化看板
docs/                      ADR、工程健康基线、需求文档.md 与 design/ 交互稿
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

国内网络安装依赖慢时，可先给 pip 配镜像：
`pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple`（再用 `--trusted-host` 视网络情况）。

开发态在浏览器里调；要看桌面窗口形态（免打包）：

```bash
pnpm build:web                                  # 后端要托管的前端产物
.venv/Scripts/python -m se_manager.desktop      # 打开桌面窗口
.venv/Scripts/python -m se_manager.desktop --serve   # 只起服务（默认 :8765）用浏览器排查
```

打包后双击 `se-manager.exe` 即可，不需要手动访问任何地址。

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `pnpm check` | 全量门禁：ruff format/check → mypy → import-linter → 体积预算 → pytest → 前端 typecheck/lint/format/test |
| `pnpm dev` | 开发双进程（后端 reload + Vite HMR） |
| `pnpm build:web` | 构建前端到 `apps/web/dist` |
| `pnpm run new:feature -- <name>` | 按模板生成同名前后端 feature 骨架（`--only api\|web`） |
| `pnpm run package` | 构建前端 + Nuitka onefile，产物为 `build/nuitka/se-manager.exe` |
| `python -m se_manager.desktop` | 免打包预览桌面窗口（需先 `pnpm build:web`） |

单跑某一项：

```bash
.venv/Scripts/python -m pytest            # Windows；Linux/macOS 用 .venv/bin/python
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m mypy
.venv/Scripts/python -m pytest -q
pnpm --dir apps/web run test              # vitest
pnpm --dir apps/web run typecheck
```

## 后端分层

依赖方向固定为 `api → features → core`，由 import-linter 在门禁里强制（见根 `pyproject.toml`）：

- `features/<name>/domain`：纯业务规则，不依赖 FastAPI、数据库与其它 feature 的 infrastructure；
- `features/<name>/application`：用例编排，可依赖同 feature 的 domain；
- `features/<name>/infrastructure`：SQLite、文件系统等实现细节；
- `features/<name>/api.py`：仅做 HTTP 适配，把请求转给 application；
- `core`：不含业务概念；`api`：只做聚合与横切端点，不写业务逻辑。

单文件 ≤300 行、单函数 ≤50 行（后端由 `scripts/check_size.py`，前端由 ESLint `max-lines` 检查）。

## 配置

环境变量前缀 `SE_MANAGER_`，也可复制 `.env.example` 为 `.env`：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SE_MANAGER_HOST` | `127.0.0.1` | 监听地址（默认只监听本机回环） |
| `SE_MANAGER_PORT` | `8765` | `--serve` 与开发服务的端口；窗口模式自动挑空闲端口 |
| `SE_MANAGER_LOG_LEVEL` | `INFO` | 日志级别 |
| `SE_MANAGER_DATA_DIR` | 打包后为 exe 所在目录；开发时为仓库内 `build/data` | 数据库、日志所在目录 |
| `SE_MANAGER_WEB_DIST` | 打包目录或仓库内 `apps/web/dist` | 前端静态文件 |
| `SE_MANAGER_MIGRATIONS_DIR` | 打包目录或仓库内 `apps/api/migrations` | 迁移 SQL 目录 |

数据库文件为 `<DATA_DIR>/se-manager.db`（打包后与 exe 同目录，便携形态，所以 exe 要放在可写目录），
首次启动自动建库并执行迁移；连接统一开启
`PRAGMA foreign_keys=ON` 与 WAL。

## 迁移

- 文件名形如 `000N_描述.sql`，按文件名顺序执行，只追加、不修改已发布的迁移；
- 每个文件在一个事务内执行，版本号记入 `schema_migration`；
- SQL 必须可幂等（`CREATE TABLE IF NOT EXISTS`、`INSERT OR IGNORE`）；
- 测试在临时目录里对迁移目录全量重放（`apps/api/tests/test_migrations.py`）。

## 打包

首次打包先装打包依赖（Nuitka 只发布 sdist，安装比常规依赖慢；未安装时构建脚本会提示）：

```bash
.venv/Scripts/python -m pip install -e "apps/api[packaging]"
pnpm run package
```

产物是单个 `build/nuitka/se-manager.exe`：双击后解包到临时目录、挑空闲端口起本地服务，并打开原生窗口；
数据库与日志都写在 exe 同目录（便携形态），因此 exe 要放在可写目录。命令行加 `--serve` 可只起服务便于排查。
注意：exe 所在目录与系统临时目录必须是**纯英文路径**（.NET Framework 加载 WebView 运行时的限制），
放在含中文的目录下会弹窗报错、窗口起不来。
打包细节与已知限制见 [`packaging/nuitka/README.md`](packaging/nuitka/README.md)。

## 相关文档

- 架构决策：[docs/adr/](docs/adr/)
- 体量基线（看趋势）：[docs/health/baseline.md](docs/health/baseline.md)
- 开发计划（分块执行）：[docs/plan/](docs/plan/)（先看 `progress.md`）
- 需求与交互稿：[`docs/需求文档.md`](docs/需求文档.md)、[`docs/design/`](docs/design/)
- 给 AI/协作者的硬约束：[`AGENTS.md`](AGENTS.md)