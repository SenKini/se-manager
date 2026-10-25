# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 `plan.md`。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | 验收后展开 M2 任务 |
| M2 字典与扩展字段 | 未开始 | — | 展开 tasks/M2.md（含本文件列出的结构债） |
| M3 作者与目录配置 | 未开始 | — | 待 M2 |
| M4 下载记录 | 未开始 | — | 待 M3 |
| M5 归档 | 未开始 | — | 待 M4；开工前确认 A-1/A-3/A-4 |
| M6 对账 | 未开始 | — | 待 M5 |
| M7 导入导出与日志中心 | 未开始 | — | 待 M5；顺序可能提前到 M6 之前 |

## 当前切片

- 里程碑：M1　切片：S7 界面 Element Plus 化　状态：已完成（2026-10-25），等待用户验收
- 本轮落盘：后端 resource / log 两个 feature（domain / application / infrastructure / api 四层）、前端资源列表页、卡片视图、
  新增-编辑表单、扩展字段占位、日志页与侧栏外壳；删除 `HomeView.vue`，`/` 重定向 `/resources`。
- S7：引入 Element Plus 2.14（全量），新增 `src/styles/element-theme.css` 把 `--el-*` 映射到设计 token；
  列表/卡片/表单/日志页与侧栏导航改用 `el-table`、`el-form`、`el-dialog`、`el-menu` 等，`layout.css` 只留布局。
- 提交：2b3e952（S1）→ a494b47（S2）→ 617fa09（S3）→ 819a952（S4）→ 47fdae5（S5）→ 收尾提交（S6）→ S7 收尾提交。

## 已验证的事实

- `pytest` 32 passed（resource 16 + log 4 + 骨架 12），`filterwarnings=error` 下无警告；ruff format/check、mypy（39 files）、
  import-linter（4 契约）、`check_size.py` 全绿；
- 前端 typecheck / ESLint / Prettier / Vitest（2 文件 5 例）/ build 全绿；`LogListView`、`ResourceListView`、`ResourceFormView` 已分包；
- 桌面形态（`python -m se_manager.desktop`）实测通过：自选端口、health 200、新建资源得 `COMIC_000002`、编辑写入 diff 日志、
  `/` 返回含 `id="app"` 的 SPA、可见窗口标题 `se-manager`（截图 `build/artifacts/m1-desktop.png`）；
- Element Plus 版界面截图（1280x820）：`build/artifacts/element-plus-resource-list.png`、`-resource-cards.png`、
  `-resource-form.png`、`-log-list.png`，与 `docs/design/` 对应屏一致；前端 5 例单测在挂 ElementPlus 插件后仍全绿；
- 编号规则：前缀取 `resource_type.key` 大写（无类型回退 `OTHER`），`前缀_000001`，删除后流水号不复用，首现按现存最大号补算；
- 日志：`log.type` 存 INFO/WARN/ERROR，content 自带「资源新增：」「编辑资源 CODE：字段 旧→新」前缀（Q-6 决定不加事件类别列）。

## 结构债（M2 处理）

- `structure_scan.py --compare .structure-baseline.json`：新增 12 组 5 行重复块，集中在分页查询样板（log/resource 的
  `size: int = 20`、`rows = conn.execute(`）与两个列表页的 `load()` / 详情弹窗状态；本轮如实记账、不改基线；
- M1 遗留（计划内）：作者下拉禁用（M6）、修正情况下拉缺（M2 字典 API）、扩展字段只读占位（M2）、批量条（M7）、二级资源入口（M5-S2）。

## 阻塞与风险

- A-1（403 日志目录类型）、A-3（删资源是否删磁盘文件）、A-4（未登记文件扫描深度）仍未确认，影响 M5/M6，见 `open-questions.md`；
- `resource.file_type_id` 只在保存时按磁盘形态判定一次，文件后续变动不会自动刷新——R-022 的「自动维护」目前是保存时机语义，M5 归档时需复核；
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收用开发态 `pnpm dev`。

## 下一步

1. 用户验收 M1（`pnpm dev`，或桌面预览）；界面已统一到 Element Plus，可直接对照 `docs/design/`；
2. 展开 `docs/plan/tasks/M2.md`：字典树读写 API + 扩展字段取值落库 + 类型/修正下拉接字典；
3. M2 收尾时抽出分页查询与列表 loading 的共用件，复跑结构门禁并把基线下调；
4. Element Plus 升级时回归 `src/styles/element-theme.css` 的变量映射（组件内部类名可能变化）。
