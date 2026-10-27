# 约束

> 出处写 `文件名 §章节`。`（推断）` = 文档没写、我判断的；`待确认` = 判断不了。
> 输入是 `E:\test-data\se-manager-测试报告.md`（代码版本 bcabe1a），本仓库 HEAD 为 b0a4265（只多一次「移除旧计划」提交），报告结论对当前代码仍然成立。

## 技术栈与命令

| # | 约束 | 出处 |
|---|---|---|
| C-01 | Python + FastAPI + SQLite（`core/db.py` 的 `Database`，外键与 WAL 已开）；前端 Vue 3 + TypeScript strict + Element Plus；打包 Nuitka 单 exe | AGENTS.md §运行形态 |
| C-02 | 后端测试：`.venv/Scripts/python -m pytest`；前端：`pnpm --dir apps/web run test`（vitest，`apps/web/tests/**/*.spec.ts`） | AGENTS.md §命令 |
| C-03 | 提交前必须 `pnpm check` 全绿（ruff format/check、mypy strict、import-linter、体积预算、pytest `filterwarnings=error`、前端 typecheck/ESLint/Prettier/Vitest） | AGENTS.md §命令 |
| C-04 | 禁止靠 `# noqa` / `# type: ignore` / `eslint-disable` 过门禁 | AGENTS.md §禁止 |
| C-05 | Agent 不执行 `pnpm run package` / 任何 Nuitka 打包 | AGENTS.md §命令 |

## 不可改动

| # | 是什么 | 为什么不能动 |
|---|---|---|
| C-10 | `apps/api/migrations/0001_schema.sql`、`0002_seed.sql` | 已发布，只能追加（AGENTS.md §迁移）。因此 `resource.code` 的**普通索引** `idx_resource_code` 保留，唯一索引必须换个名字另建 |
| C-11 | 结构/种子改动一律写 `apps/api/migrations/incremental.sql`（唯一增量脚本，每次启动重跑，逐条幂等） | AGENTS.md §迁移 |
| C-12 | 冻结态数据目录 = exe 所在目录；开发态 = `build/data` | AGENTS.md §运行形态 |
| C-13 | 依赖方向 `api → features → core`；`features.<x>.domain` 只依赖标准库与同 feature 的 domain/application | AGENTS.md §目录边界（import-linter 强制） |
| C-14 | 时间一律 `YYYY-MM-DD HH:MM:SS` 文本；日志只写数据库（`log` 表），文案走 `core/logfmt.py` | AGENTS.md §代码约定 |
| C-15 | 前端弹窗用 `.el-dialog` + `max-height` 内部滚动，任何窗口高度不得出现全局滚动条；表格列不用 `show-overflow-tooltip` | AGENTS.md §代码约定 |
| C-16 | 下拉选项走字典接口 `/api/dictionaries/options`，不新增大类专用端点 | AGENTS.md §代码约定 |

## 体量红线（决定「怎么改」，不只是「改哪里」）

| # | 现状 | 余量 | 对计划的要求 |
|---|---|---|---|
| C-20 | `apps/api/src/se_manager/features/impexp/application/preflight.py` 293 行 | 7 行 | M3 必须先拆包，不能就地加校验 |
| C-21 | `apps/api/src/se_manager/features/resource/infrastructure/repository.py` 295 行 | 5 行 | M4 加筛选/排序参数前先拆 SQL 片段 |
| C-22 | `apps/web/src/features/resource/pages/ResourceListView.vue` 299 行 | 1 行 | M4 的筛选/排序/批量删除必须新建子组件 |
| C-23 | `apps/web/src/features/archive/pages/ArchiveReviewView.vue` 274 行 | 26 行 | M5 的清理与勾选语义改动要抽 composable |
| C-24 | 单文件 ≤300 行、单函数 ≤50 行（`scripts/check_size.py` + ESLint `max-lines`） | — | 新逻辑优先进新文件，顺手把超预算文件拆开 |

## 测试与验证口径

| # | 约束 | 出处 |
|---|---|---|
| C-30 | 每个修复都要有可失败一次的回归用例：后端放 `apps/api/tests/`，前端放 `apps/web/tests/` | （推断）AGENTS.md 门禁要求 + 报告全部为可复现行为 |
| C-31 | 报告已留下复现现场：`E:\test-data\import`（xlsx 坏数据）、`E:\test-data\shots`（截图 01–79）、`E:\test-data\cdp.mjs`（CDP 驱动脚本） | 测试报告 §测试数据与现场 |
| C-32 | 数据库现状可能已有重复编号（报告收尾已手工清理两条，但用户真实库未知） | 测试报告 §收尾清理 |
| C-33 | 现有测试已覆盖归档/导入/对账主路径，改校验层后这些测试是主要回归网 | `apps/api/tests/test_archive_execute.py`、`test_impexp_api.py`、`test_reconcile_api.py` |

## 产品口径

| # | 约束 | 出处 |
|---|---|---|
| C-40 | 需求文档是验收口径来源；与 AGENTS.md 冲突时（如二级资源命名）必须先拍板，不许默认选一边 | AGENTS.md §文档 + 需求 §3.1-4 冲突 |
| C-41 | 对账**只读**，不得借修 bug 之名加「自动修复」动作 | 需求文档 §3.6-4 |
| C-42 | 导入覆盖「仅删记录，不移动/不删除磁盘文件」；归档覆盖则相反（删文件） | 需求文档 §4-10、§3.1-4 |
| C-43 | 单用户本地应用，不做权限体系；路径操作限制在配置目录内 | 需求文档 §5 |

## 红线

- C-50 不得为了让重复编号「看起来消失」而删除用户资源记录或磁盘文件。
- C-51 不得在预检阶段写库（预检必须只读）。
- C-52 不得为修一个 bug 顺手重写整模块；报告里的根因都已定位到函数级。
