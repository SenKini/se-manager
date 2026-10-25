# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 `plan.md`。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | — |
| M2 字典与扩展字段 | 已完成 | S1 字典树 / S2 写与删除校验 / S3 字典页 / S4 字段定义 CRUD / S5 字段页与资源扩展值 / S6 下拉统一与汇合 | 展开 M3 |
| M3 作者与目录配置 | 未开始 | — | 展开 tasks/M3.md |
| M4 下载记录 | 未开始 | — | 待 M3 |
| M5 归档 | 未开始 | — | 待 M4；开工前确认 A-1/A-3/A-4 |
| M6 对账 | 未开始 | — | 待 M5 |
| M7 导入导出与日志中心 | 未开始 | — | 待 M5；顺序可能提前到 M6 之前 |

## 当前切片

- 里程碑：M2　切片：S6 汇合验收　状态：已完成（2026-10-25）
- M2 落盘：
  - 后端新增 `features/dictionary/`（树、下拉选项、项的增改、带引用校验的批量删）与 `features/field/`（按资源类型的字段定义 CRUD、类型变更兼容校验、挂载规则）；资源读写接受 `extras` 并回带 `extras`（含字段标签）。
  - 前端新增字典页（`/dictionaries`）与字段页（`/fields`）；资源表单的类型下拉改读 `/api/dictionaries/options?root_id=2`，扩展字段按 type 渲染 number/date/text 输入并在编辑态回填。
  - 删除过渡端点 `/api/resources/types`、`/api/resources/field-definitions`。
- 提交：e7583ba（S1–S3）→ M2 收尾提交（S4–S6，含文档与基线）。

## 已验证的事实

- `pnpm check` 全绿：pytest 50 passed、ruff format/check、mypy（61 files）、import-linter（4 契约）、`check_size`、前端 typecheck / ESLint / Prettier / Vitest（4 文件 12 例）/ build。
- 字典：6 个大类、资源类型 201–205 与剧集 606（三级）、`builtin` 判定基于种子 id；被资源/目录/下载/作者类型/字段引用的项批量删除时跳过并返回中文原因。
- 字段：只能挂 201–205 与 606；key 同类型唯一；`text→number` 存量非法值返回 409 且 `details.conflicts` 列出资源编号与值；删除级联清空 `resource_extra` 并写日志。
- 汇合验收（开发态）：改字典 203 label 后下拉立即变化；给 203 加 `episodes(number)` 后，`POST /api/resources` 传「第一集」→400「「第一集」不是合法数字」，传「12」→201 且 `extras` 带 `field_label:"集数"`；验收数据已清理。
- 桌面形态与数据目录不变：开发态数据库 `build/data/se-manager.db`，打包后与 exe 同目录（ADR 0004）。

## 结构债

- `structure_scan.py --compare .structure-baseline.json`：无新增 >800 行文件（仍只有 `docs/design/build.mjs`）；后端 `_ancestors` 与 `repository.ancestor_chain` 的重复已消除。
- 前端三个列表页的 `load(false)` / `<footer class="pager">` / `selectedId.value = data.roots[0]?.id ?? null` 仍是 5 行级重复（3 处以上），计划 M3 开工时抽 `composables/usePagedList` 与通用 `PagerFooter` 组件，再下调基线；本轮如实记账，不改基线。
- `DictionaryView.vue` 约 315 行（ESLint 的 max-lines 未计空行/注释所以通过），M3 若继续加功能需拆组件。
- M1 遗留：作者下拉禁用（M3）、修正情况下拉缺（M2 已具备字典 API，表单接入随 M3）、批量条（M7）、二级资源入口（M5-S2）。

## 阻塞与风险

- A-1（403 日志目录类型）、A-3（删资源是否删磁盘文件）、A-4（未登记文件扫描深度）仍未确认，影响 M5/M6，见 `open-questions.md`；
- `resource.file_type_id` 只在保存时按磁盘形态判定一次，文件后续变动不会自动刷新——R-022 的「自动维护」目前是保存时机语义，M5 归档时需复核；
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态 `pnpm dev`。

## 下一步

1. 展开 `docs/plan/tasks/M3.md`：作者列表/表单/删除、目录配置列表/表单、资源表单接入作者下拉与修正情况；
2. M3 开工时先抽前端分页与加载样板（见结构债），再继续加页面，避免重复块继续变多；
3. Element Plus 升级时回归 `src/styles/element-theme.css` 的变量映射。
