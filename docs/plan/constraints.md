# 约束

> 出处写 `文件名 §章节`；`（推断）` = 文档没写、我判断的；`待确认` = 判断不了。
> 需求基线：`docs/需求文档.md` v0.3（初稿）；UI 基线：`docs/design/` 26 屏静态稿；表结构：`apps/api/migrations/0001_schema.sql`。

## 技术栈与版本

| # | 约束 | 出处 |
|---|---|---|
| C-01 | 后端 Python ≥3.12,<3.14；FastAPI + uvicorn + pydantic v2，入口 `se_manager.desktop`（单 exe 桌面窗口） | 仓库现状 / ADR 0004 |
| C-02 | 前端 Vue 3 + TS strict + Vite 6 + Pinia 3 + Vue Router 4 + Element Plus 2.14，Vitest 5 + jsdom | 仓库现状 / ADR 0005 |
| C-03 | 发行形态是 Nuitka `--onefile` 单 exe（约 30 MB），GUI 依赖（pywebview/pythonnet）懒加载 | ADR 0004 |
| C-04 | 存储是本地单文件 SQLite，连接统一走 `core/db.py`（`PRAGMA foreign_keys=ON`、WAL） | 需求 §1.3、§5 |
| C-05 | 时间一律 `YYYY-MM-DD HH:MM:SS` 文本（本地时区），排序即时间序 | 需求 §1.3 |
| C-06 | 后端分层 `api → features → core`，由 import-linter 强制；`features.*.domain` 禁 fastapi/sqlite3/其它 feature | `pyproject.toml`、AGENTS.md |
| C-07 | 单文件 ≤300 行、单函数 ≤50 行；`pnpm check` 十步全绿才能提交 | AGENTS.md、`scripts/` |
| C-08 | 迁移只追加（`apps/api/migrations/NNNN_*.sql`），已发布脚本不得修改；SQL 必须幂等 | 需求 §1.3、ADR 0002 |
| C-09 | 打包后数据目录 = exe 所在目录（`se-manager.db`、`logs/`），开发态为仓库内 `build/data` | `core/paths.py`、ADR 0004 |
| C-10 | exe 目录与 `%TEMP%` 必须纯 ASCII，否则 .NET 拒绝加载 WebView 运行时（`0x80131515`） | ADR 0004 |
| C-11 | 单机单用户，不做账号与权限（§5 安全只要求路径限制在配置目录内） | 需求 §5 |
| C-12 | 前端视觉沿用设计稿 token（纸质档案风）：`--app #f6f1e6`、`--surface #fffdf7`、`--brass #9a6b22`、Noto Serif SC | `docs/design/styles.css` |
| C-13 | 界面一律用 Element Plus 组件实现；`--el-*` 变量在 `apps/web/src/styles/element-theme.css` 映射到设计 token，页面内不写组件库私有样式副本 | ADR 0005 |

## 不可改动

| # | 是什么 | 为什么不能动 |
|---|---|---|
| C-20 | 基础迁移 `0001_schema.sql`/`0002_seed.sql` 已发布不可改；增量改动统一写 `incremental.sql`，每次启动重跑、必须幂等 | 用户已有库按旧脚本执行过；单一增量文件便于审阅 |
| C-21 | 字典固定 id：101/102/103（下载状态）、201–205（资源类型）、301/302（文件类型）、401/402/404（目录类型）、501–503（修正）、601–603（收藏）、606（剧集）、701–706（扩展字段） | 设计稿、需求条款与旧数据都按 id 引用 |
| C-22 | 字典初始化用 `INSERT OR IGNORE`，只补缺失，不覆盖用户改过的 `label/key/value` | 需求 §3.7-5 |
| C-23 | `download_record.author` 是自由文本，**不**关联 `author` 表 | 需求 §3.3-1，schema 注释 |
| C-24 | 资源层级只有两级（`level` 0/1），与磁盘目录层数无关；二级资源不占列表行 | 需求 §3.2-2 |
| C-25 | 对账只读：不得提供任何修复/登记/重建动作，也不得写业务表 | 需求 §3.6-4 |
| C-26 | 日志只追加，界面不可改不可删，不提供清理 | 需求 §3.9-6 |

## 外部依赖与契约

| # | 依赖 | 版本 / 形态 | 契约要点 |
|---|---|---|---|
| C-30 | `resource_code_sequence` | 表 | 按前缀记 `last_serial`；编号 = `前缀_%06d`；删除不复用；首现按 `resource` 现存最大号补算 |
| C-31 | `resource_type` 树 | 表 | 三级：大类（parent NULL）→ 选项 → 二级资源类型（仅资源类型大类使用） |
| C-32 | `resource_type_field` / `resource_extra` | 表 | 字段定义随类型，值随资源；值列 TEXT，真实类型由 `type` 决定（text/date/number） |
| C-33 | `config` 主目录唯一索引 `idx_config_main_per_type` | 部分唯一索引 | 切换主目录必须在同一事务内先清旧主目录，否则索引冲突 |
| C-34 | Excel 导入导出 | `.xlsx` 单向唯一格式（§4.8–4.10） | 只支持 xlsx，不做 csv/json；列按表头名匹配、列序可变、多余列忽略 |
| C-35 | 系统默认应用打开文件 | Windows（推断：`os.startfile`） | 文件不存在必须提示并显示路径，不静默失败 |

## 合规红线

- C-40 跨表写（归档、主目录切换、级联删除、导入整批）必须单事务提交（需求 §4.1）。
- C-41 归档失败整条回滚，来源记录状态不变，WARN 日志（需求 §3.1-5）。
- C-42 同名冲突不得静默覆盖或自动加后缀（需求 §3.1-5、§4.6）。
- C-43 批量操作逐条校验逐条提交、单条失败不阻断其余（下载记录批量推进除外，整批拒绝）（需求 §4.7）。
- C-44 代码里不得写死字典文案，一律读 `resource_type`（需求 §4.4）。
- C-45 路径操作限制在配置目录内，跨盘移动直接拒绝（需求 §3.1 规则、§5 安全）。
