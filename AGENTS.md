# AGENTS.md

本地单机资源管理器（Python + Vue 3 + Nuitka），发行形态是**便携文件夹**（Nuitka standalone + pywebview + WebView2 窗口），
不是浏览器网站。前端与后端在同一个 pnpm workspace 里，所有命令都从仓库根执行。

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
| 安装打包依赖（Nuitka + pywebview） | `.venv/Scripts/python -m pip install -e "apps/api[packaging]"` |
| 打包便携版 | **仅用户本人执行** `pnpm run package`（产物 `build/nuitka/se-manager-<版本号>/` 目录及同名 zip）；Agent 不打包 |
| 免打包预览桌面窗口 | `pnpm build:web` 后 `.venv/Scripts/python -m se_manager.desktop` |
| 新建 feature 骨架 | `pnpm run new:feature -- <name>` |

门禁包含：ruff format --check、ruff check、mypy（strict）、import-linter、单文件/单函数体积预算、
pytest（`filterwarnings=error`）、前端 typecheck、ESLint、Prettier、Vitest。禁止用“跳过检查”的方式让门禁变绿。

## 运行形态

- 入口是 `se_manager.desktop`（`python -m se_manager` 同）：后台线程起 uvicorn → 轮询 `/api/health` → 打开窗口；
  关窗即停服务，端口自动挑选；`--serve` 只起服务（默认 :8765）用于排查；
- pywebview / WebView2 只在 Windows 生效，GUI 依赖必须在函数内懒加载，保证 CI 与测试不需要它；
- 打包是 Nuitka `--standalone`，前端产物由 `web/`、迁移脚本由 `migrations/` 随包带上；产物是可整体拷贝的目录；
- 数据目录随 exe 走（便携形态）：冻结态 `default_data_dir()` 返回 exe 所在目录，数据库落在那里；日志只写数据库，不再落日志文件；
  开发态数据目录是仓库内 `build/data`（不写系统用户目录，受限环境也能直接跑），别把冻结态的路径改回去；
- 不要在代码里打开外部浏览器或写死监听端口；
- `pnpm dev` 启动前会检查 8765，被占用直接报错退出：uvicorn --reload 不会挂载新增路由，复用旧进程会看到 405 或假故障；
- 便携版不再依赖 onefile 解包缓存；程序目录需可写（数据库与 exe 同目录），避免只读目录或网络盘；中文路径已纳入验证范围。

## 目录边界（import-linter 强制）

- 依赖方向：`se_manager.api → se_manager.features → se_manager.core`，不得反向；
- `features.<name>.domain` 只能依赖标准库与同 feature 的 domain/application，禁止 fastapi、sqlite3 与其它 feature 的实现；
- 跨 feature 复用走对方的 application 接口，不 import 对方的 infrastructure；
- `core` 放基础设施（配置、DB、迁移、错误、日志），不写业务概念；
- 新代码一律放进 `features/<name>/`，用 `new:feature` 生成，然后在
  `apps/api/src/se_manager/api/router.py` 与 `apps/web/src/router/index.ts` 注册。

## 体量预算

- 单个源文件 ≤300 行，单个函数 ≤50 行（后端 `scripts/check_size.py`，前端 ESLint `max-lines`）；
- 超了就拆模块/拆函数，不要放宽阈值；趋势看 `docs/health/baseline.md`。

## 代码约定

- Python：ruff format（行宽 100）、ruff check（E/F/W/I/UP/B/SIM/C4/RUF/C90）、mypy strict；公共 API 要类型标注；
- 前端：TypeScript strict（含 `noUncheckedIndexedAccess`）、Vue 3 `<script setup lang="ts">`、Prettier（无分号、单引号、100 列）；
- 界面一律用 Element Plus（`el-table`/`el-form`/`el-dialog`/`el-menu` 等），主题变量只在 `apps/web/src/styles/element-theme.css` 映射到设计 token，不在页面里手写等价控件；
- 双栏/卡片页复用 `apps/web/src/styles/layout.css` 的 `.workspace` + `.panel`（标题栏/内容/底注）与其中 1180px、900px 断点；页面骨架 `.app` 固定视口高度、内容区自己滚动，弹窗用 `.el-dialog` 的 `max-height` + body 内部滚动，任何窗口高度下都不能出现全局滚动条；表格列不要再用 `show-overflow-tooltip`；
- HTTP 错误统一抛 `se_manager.core.errors.AppError(code, status_code, message)`（需要带冲突清单时传 `details=`），由全局处理器转成 JSON；
- 需要用户挑本地文件或目录时调 `POST /api/files/pick` / `POST /api/files/pick-dir`（后端 `core/filedialog.py` 弹 Windows 原生对话框，取消返回 `{"path": null}`，非 Windows 返回 501），前端用 `@/api/files` 的 `pickFile()` / `pickDirectory()`；
- 下拉选项一律走字典：`GET /api/dictionaries/options?root_id=`（资源类型 2、修正情况 5…），前端用 `features/dictionary/api.ts` 的 `listOptions(rootId)`，不要新增大类专用的选项端点；树形层级判断用 `features/dictionary/types.ts` 的 `DICT_DEPTH_ROOT` / `DICT_DEPTH_ITEM` / `DICT_DEPTH_SUB`（1/2/3），按钮文案按 `DICT_DEPTH_ITEM` 区分「新增二级 / 新增三级」，不要写死数字；
- 资源列表按作者/日期筛选用 `GET /api/resources?author_id=&date_from=&date_to=`（日期闭区间），导出沿用同一组参数；
- 资源列表按「资源分类」分 tab（`ResourceTypeTabs`：`全部` + 一级类型 201–205，取代筛选栏里的类型下拉）：`全部` 只显示公有列（编号/标题/类型/作者/修正/日期），选中某一分类时在公有列后追加该分类的扩展字段列（定义走 `GET /api/fields?type_id=`，值取列表项的 `extras`，列表接口因此也返回 `extras`）；搜索只覆盖编号/标题/别名/备注，不搜扩展字段，扩展列不排序；筛选栏的 `showType` / `showAuthor` 开关给二级资源页复用；
- 扩展字段定义只挂资源类型（201–205 与三级 606）的下级：`GET /api/fields?type_id=` 取定义、`PATCH /api/fields/{id}` 改类型（存量值解析失败返回 409 与 `details.conflicts`），资源读写的 `extras: [{field_id, value}]` 由后端按定义校验类型；前端判断「一级资源类型」用 `@/features/dictionary/types` 的 `RESOURCE_TYPE_ROOT_ID`，不写死 2；
- 字典项/字段被引用时不要硬删：字典批量删返回 `skipped` 与中文原因，字段删除依赖 `resource_extra` 的级联；
- 作者类型只接受资源类型 201–205（`author_type` 去重）；删作者必须手动级联（`resource_extra → 二级 → 一级 → author_type → author`），先调 `GET /api/authors/{id}/delete-preview` 展示影响面；
- 目录配置类型固定 401–404，同类型只能有一个主目录（部分唯一索引兜底）；归档/对账取主目录一律用 `get_main_dir`，不要自己查 `config` 表；主目录删除会被跳过，需先切主；
- 二级资源只挂在父资源目录内（`parent_id`，`level=1`），不占资源列表行；父级删除用 `POST /api/resources/delete`，级联删除二级与扩展值，并删除数据目录（402 主目录）内的文件/目录，返回 `files_deleted` / `files_skipped`（目录外、不存在、失败都跳过并给原因）；导入覆盖删库时传 `delete_files=False`；编辑资源时通过 `POST /api/resources/{id}/open` 用系统默认程序打开文件，二级同样可打开；新增资源可选 `file_path`（绝对路径），保存时按 402 主目录搬入并按编号命名（一级、二级同样按自身编号命名 `{code}{ext}`；二级是目录时无扩展名，未勾选为二级的子条目保持原名），失败回滚；归档侧一并回滚已改名的二级文件名；一级资源 `file_type_id` 为 301（单个文件）时不给二级入口（列表「二级」按钮与二级页「新增二级」入口要求该资源类型拥有二级类型、且父级不是单文件，判断单文件用 `features/resource/fileTypes.ts` 的 `FILE_TYPE_FILE`，不写死 301），写入与导入预检都由 `resource/application/checks.py::child_issues` 的 `parent_file_type` 拦住，归档侧记为逐条失败项（不是 400）；二级资源的类型只能选上级类型下的二级类型（如 203 动画 ↔ 606 剧集），上级还没有二级类型时才沿用上级类型，越级在创建与 PATCH 时都返回 400；二级编号前缀取二级类型自身的 key（归档时默认取上级类型的第一个二级类型）；二级列表是独立页面 `/resources/:id/children`（`ResourceChildrenView`），与一级列表共用同一套骨架（`PageHeader` + `ResourceTypeTabs` + `ResourceFilterBar` + `ResourceTable`/`ResourceCardGrid` + `ResourceBatchBar`（批量填写 / 批量分配封面 / 批量删除）+ `PagerFooter` + `useSelectAll` 跨页全选），差别只有：没有作者搜索、没有「二级」入口；分类 tab 是上级类型下的二级类型（`全部` + 各二级类型），扩展列跟随选中的 tab；`GET /api/resources/{id}/children` 的 `page` / `size` / `type_id` / `keyword` / `correction_id` / `date_from` / `date_to` / `sort_by` / `sort_order` 与一级列表同口径（仓储层共用一个查询，只是多一个 `parent_id` 条件），不再提供跨父级的 `GET /api/resources/children`；
- 下载记录状态只能由操作单向 101 待下载 → 102 待归档（103 已归档由归档流程写），创建/编辑接口不接受 `download_status_id`（422）；转 102 必须绝对路径且磁盘存在；批量推进（`POST /api/downloads/promote`）是整批语义——任一条不合规就整批不改并逐条返回 `rejected`；`POST /api/downloads/archive` 只把手动的 102 记录标成 103（其余进 `rejected`）；`POST /api/downloads/delete` 删记录但不删磁盘文件；
- 归档入口 `/archive` 只有两块跳转（不做内联勾选）：`/archive/downloads`（选可归档下载记录，`ArchiveDownloadsView`）与 `/archive/scan`（选扫描范围，`ArchiveScanView`）；两页结构一致（步骤条 + 表格勾选 + 「下一步 · 确认一级清单」），勾选结果写进 sessionStorage 再进 `/archive/review`；
- 归档执行 `POST /api/archive/execute` 的 `mode`：`incremental` 追加、`replace` 先删除所选作者名下全部一级资源再写入（每条都必须有作者）；归档条目可预填资源字段（`cover_path`、`correction_id`、`extras` 等），归档条目对话框只负责勾选二级条目，二级的标题/类型/作者/日期/封面/扩展字段在「确认清单」展开行里逐条编辑（`ArchiveChildEditor` + `ChildItemDialog`），勾选状态随条目保存；编号仍由系统分配，`POST /api/archive/preview-codes` 传 `items: [{type_id, children: [type_id|null]}]` 才能预览含二级的连续编号；前端在执行前必须弹二次确认（`features/archive/confirm.ts` 的 `confirmArchive`）；下载来源的「已下载路径」是目录时，接口带 `is_dir=true` 与一层 `children`（`files.list_entries`，不递归也不统计子树大小），下载记录清单页把它带进 `child_options`；归档成功后源目录搬空则由 `files.prune_empty_dir` 删掉（只清一层，两个主目录受 `protected` 保护）；部分失败时成功条目移出清单，失败条目留下来并在行内标「失败 / 移除」（`useArchiveResult` 的 `pruneItems` 返回 `failedKeys`、`removeKeys` 执行剔除）；
- 主动备份走 `POST /api/backups` / `GET /api/backups`（`VACUUM INTO`，优先 404 备份主目录，否则数据库同目录 `backups/`，不自动清理）；日志文案统一用 `core/logfmt.py` 的 `entry/field/changed/ref/display`：首行「动作：对象」（如 `新增资源：COMIC_000001 标题`），随后可选「执行前：」「执行后：」两段，段内每行「字段: 值」（ASCII 冒号）；新增/批量/状态类只给执行后，编辑给两段，删除只给执行前；label 带 key 用 `ref()` 输出「标签（key）」，空值经 `display()` 输出「无」；不要手写日志文案；日志只写数据库（`log` 表），导出仍走 `GET /api/logs/export`；
- 导入导出统一走 `features/impexp`：导出 xlsx（`GET /api/impexp/export?kind=resource|download|author`，按当前筛选）、模板（`GET /api/impexp/template?kind=`）、预检与导入（`POST /api/impexp/preflight` / `POST /api/impexp/import`，base64 xlsx、整批单事务、预检有错不写）；覆盖模式会先把数据库 VACUUM INTO 到 404 备份目录；扩展列的表头是「扩展:字段名」，列识别按表头名而非列序；
- 资源/作者的批量填写走 `POST /api/resources/batch` 与 `POST /api/authors/batch`（只改传入字段、逐条跳过不存在项、写一条汇总日志），前端用各自 feature 的 `*BatchDialog` 独立弹窗；归档批量填写用 `ArchiveBatchDialog` 只改待提交清单、不发请求；
- 资源编号前缀取类型 `resource_type.key` 原样（不转大小写）：606 的 key 是 `episode`，子资源编号就是 `episode_000001`；没有 key 时前缀用 `OTHER`；`code` 全局唯一且不可修改（`idx_resource_code_unique` 兜底），存量有重复时启动会被 `ensure_unique_codes` 拒绝并列出重复清单；
- 对账只读：`POST /api/reconcile/jobs` 起后台任务（结果只在内存、只保留最近 20 个），轮询 summary、`/cancel` 中断，差异固定五类并支持 `kind=all` 合成；比对路径里禁止写库，xlsx 导出集中在 `features/reconcile/infrastructure/xlsx.py`；一级条目按资源编号匹配（目录名或文件名去扩展名，匹配不到才回退 `file_path`），且只有该资源库里存在二级资源时才进入它的目录再扫一层（`queries.py` 的 `ENTRY_DEPTH=1`），没有二级资源的目录不向下扫描；目录类型只决定扫描根、不改差异判定，前端用 `features/reconcile/scopeNote.ts` 解释这两种读法，导出/复制的差异路径用 `features/reconcile/collectPaths.ts` 按后端 `limit` 上限（500）分页取全分类；
- 数据库连接必须经由 `core/db.py` 的 `Database`（已开启 `PRAGMA foreign_keys=ON` 与 WAL），不要自己 `sqlite3.connect`；feature 的 `api.py` 用 `core/web.py` 的 `get_database(request)` 取库，不要再写本地 `_database`；
- 字段值归一化用 `core/values.py` 的 `optional_text`（`strip=True` 表示先去掉首尾空白）/ `optional_int`，日志里的新旧值用 `core/logfmt.py` 的 `display`；前端分页栏用 `apps/web/src/components/PagerFooter.vue`；
- 时间一律存 `YYYY-MM-DD HH:MM:SS` 文本（本地时区），排序即时间序。

## 迁移

- 基础迁移只有 `apps/api/migrations/0001_schema.sql`（建表+索引）与 `0002_seed.sql`（种子），已发布，**只能追加、不能修改**；空库按文件名顺序跑一次并记入 `schema_migration`；
- 之后所有结构/种子改动一律写进 `apps/api/migrations/incremental.sql`（**唯一一份增量脚本**，每次启动都完整重跑、不记版本）：每条语句必须幂等，同一件事只保留一条最终形态的语句，不写历史版本；已发布的基础迁移不要动；
- 改表结构要同步更新 `docs/需求文档.md` 里的表说明；迁移在应用启动与测试中重放，必须在空库与已有库上都跑通。

## 禁止

- 提交 `.env`、数据库文件、`node_modules`、`.venv`、构建产物；
- 在仓库里写死本机绝对路径；
- 为了过检查改 `# noqa`/`# type: ignore`/`eslint-disable` 而不修根因；
- 在 `core` 或 `api` 层堆业务逻辑；
- 直接提交未经 `pnpm check` 的改动；
- 由 Agent 运行 `pnpm run package` 或任何 Nuitka 打包命令（打包一律由用户执行）。

## 文档

- 架构决策：`docs/adr/`（monorepo 分片、SQLite 迁移、Nuitka 打包、桌面外壳与便携发行、Element Plus）
- 开发计划（里程碑/切片/任务）：`docs/plan/`，开工先看 `progress.md` 与 `tasks/<当前里程碑>.md`
- 工程健康基线：`docs/health/baseline.md`
- 需求与设计稿：`docs/需求文档.md`、`docs/design/`
