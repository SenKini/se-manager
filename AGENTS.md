# AGENTS.md

本地单机资源管理器（Python + Vue 3 + Nuitka），发行形态是**单个 exe**（Nuitka onefile + pywebview + WebView2 窗口），
不是浏览器网站，中文路径可直接运行。前端与后端在同一个 pnpm workspace 里，所有命令都从仓库根执行。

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
| 打包单文件 exe | **仅用户本人执行** `pnpm run package`（产物 `build/nuitka/se-manager-<版本号>.exe`） |
| 免打包预览桌面窗口 | `pnpm build:web` 后 `.venv/Scripts/python -m se_manager.desktop` |
| 新建 feature 骨架 | `pnpm run new:feature -- <name>` |

`pnpm check` 覆盖 ruff、mypy（strict）、import-linter、单文件/单函数体积预算、pytest（`filterwarnings=error`）、
前端 typecheck/ESLint/Prettier/Vitest。禁止用“跳过检查”的方式让门禁变绿。

## 运行形态

- 入口 `se_manager.desktop`：后台起 uvicorn → 轮询 `/api/health` → 开窗，关窗停服务；`--serve` 只起服务（默认 :8765）；
- pywebview / WebView2 只在 Windows 生效，GUI 依赖必须在函数内懒加载，CI 与测试不安装它；不要在代码里开外部浏览器或写死端口；
- 数据目录随外层 exe 走（onefile 下取 `__compiled__.containing_dir`，不能用指向解包目录的 `sys.executable`），
  开发态固定在仓库 `build/data`；日志只写数据库，不落日志文件；
- 单文件首次启动解包到 `%TEMP%\se-manager\<版本号>` 并缓存，程序目录必须可写；中文路径靠随包解压的
  `<exe>.config`（`loadFromRemoteSources`）放行 .NET 程序集，别删这份配置。细节见 `packaging/nuitka/README.md`；
- 构建目录若带 Windows 低完整性标签（DSH 工作区）或 `.venv/Scripts/python.exe` 继承 Low，产物 exe 会继承 Low，
  双击时无法写 `%TEMP%` 而静默失败；`build.py` 会先检查打包进程完整性、构建后再 `icacls <exe> /setintegritylevel Medium`，
  失败直接中断构建并给出修复命令（先给 python.exe 升标签，见 `packaging/nuitka/README.md`）；
- `pnpm dev` 启动前检查 8765，被占用直接报错退出：复用旧进程会因 uvicorn --reload 不挂载新路由而看到 405 或假故障。

## 目录边界（import-linter 强制）

- 依赖方向 `se_manager.api → se_manager.features → se_manager.core`，不得反向；
- `features.<name>.domain` 只依赖标准库与同 feature 的 domain/application，禁止 fastapi、sqlite3 与其它 feature 的实现；
- 跨 feature 复用走对方的 application 接口；`core` 只放基础设施（配置、DB、迁移、错误、日志），不写业务概念；
- 新代码放进 `features/<name>/`（用 `new:feature` 生成），再在 `api/router.py` 与 `apps/web/src/router/index.ts` 注册。

## 体量预算

- 单文件 ≤300 行、单函数 ≤50 行（`scripts/check_size.py`、前端 ESLint `max-lines`），超了就拆，不放宽阈值；趋势看 `docs/health/baseline.md`。

## 代码约定

- Python：ruff format（行宽 100）、ruff check（E/F/W/I/UP/B/SIM/C4/RUF/C90）、mypy strict，公共 API 要类型标注；
- 前端：TypeScript strict（含 `noUncheckedIndexedAccess`）、Vue 3 `<script setup lang="ts">`、Prettier（无分号、单引号、100 列）；
- 界面一律用 Element Plus；主题变量只在 `apps/web/src/styles/element-theme.css` 映射设计 token，不在页面手写等价控件；双栏/卡片页复用 `layout.css` 的 `.workspace` + `.panel` 与 1180px、900px 断点，页面不得出现全局滚动条，弹窗用 `.el-dialog` 的 `max-height` + body 内部滚动，表格列不用 `show-overflow-tooltip`；
- 表格列宽统一由全局指令 `v-auto-fit-columns` 处理（`lib/autoFitColumns.ts`）：按内容自适应、单列上限 320px，操作/选择/展开列保持声明宽度，表格宽度由各列按比例摊满；不要再给数据列写死宽度；
- HTTP 错误统一抛 `core.errors.AppError(code, status_code, message)`（冲突清单传 `details=`），由全局处理器转 JSON；数据库连接必须经 `core/db.py` 的 `Database`（`foreign_keys=ON` + WAL），feature 的 `api.py` 用 `core/web.py` 的 `get_database(request)` 取库；
- 字段值归一化用 `core/values.py` 的 `optional_text` / `optional_int`，日志新旧值用 `core/logfmt.py` 的 `display`；前端分页栏用 `components/PagerFooter.vue`；时间一律存 `YYYY-MM-DD HH:MM:SS` 文本（本地时区）。

## 迁移

- 基础迁移只有 `0001_schema.sql`（建表+索引）与 `0002_seed.sql`（种子），按文件名执行一次并记入 `schema_migration`，**已发布，只能追加、不能修改**；
- 其余结构/种子改动一律写 `incremental.sql`（唯一增量脚本，每次启动完整重跑、不记版本），每条语句必须幂等，同一件事只保留最终形态；迁移在启动与测试中重放，空库与已有库都要跑通。

## 禁止

- 提交 `.env`、数据库文件、`node_modules`、`.venv`、构建产物；
- 在仓库里写死本机绝对路径；
- 为了过检查改 `# noqa` / `# type: ignore` / `eslint-disable` 而不修根因；
- 在 `core` 或 `api` 层堆业务逻辑；
- 直接提交未经 `pnpm check` 的改动；
- 由 Agent 运行 `pnpm run package` 或任何 Nuitka 打包命令（打包一律由用户执行）。

## 文档

- 架构决策：`docs/adr/`；工程健康基线：`docs/health/baseline.md`；
- 打包与发行细节：`packaging/nuitka/README.md`。
