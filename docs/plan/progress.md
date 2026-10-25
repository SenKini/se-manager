# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 `plan.md`。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | — |
| M2 字典与扩展字段 | 已完成 | S1 字典树 / S2 写与删除校验 / S3 字典页 / S4 字段定义 CRUD / S5 字段页与资源扩展值 / S6 下拉统一与汇合 | — |
| M3 作者与目录配置 | 已完成 | S1 作者 CRUD / S2 删除级联 / S3 目录与主目录 / S4 路径校验与目录选择 / S5 作者页与目录页 / S6 汇合 | — |
| M4 下载记录 | 已完成 | S1 CRUD 与列表 / S2 状态流转与路径校验 / S3 批量推进整批拒绝 / S4 前端列表与表单 / S5 可归档池与汇合 | 展开 M5 |
| M5 归档 | 未开始 | — | 展开 `tasks/M5.md`；开工前确认 A-1/A-3/A-4 |
| M6 对账 | 未开始 | — | 待 M5 |
| M7 导入导出与日志中心 | 未开始 | — | 待 M5；顺序可能提前到 M6 之前 |

## 当前切片

- 里程碑：M4　切片：S5 可归档池与汇合验收　状态：已完成（2026-10-25）
- M4 落盘：
  - 后端新增 `features/download/`：状态 101 待下载 / 102 待归档 / 103 已归档，只允许 101→102；
    转 102 要求路径必填 + 绝对 + 磁盘存在；批量推进整批校验、整批拒绝并列原因；
    删除只删库不删磁盘；`GET /api/downloads/archivable` 供 M5 归档取池。
  - 前端新增 `/downloads`、`/downloads/new`、`/downloads/:id/edit` 三个路由与拒绝弹窗、详情弹窗；
    状态/类型下拉统一走字典 `options`。
- 提交：M4 后端与前端一个提交（下载记录 CRUD、状态单向推进与批量标记）。

## 已验证的事实

- `pnpm check` 全绿：ruff format/check、mypy、import-linter（4 契约）、`check_size`、
  pytest（download 8 例在内）、前端 typecheck / ESLint / Prettier / Vitest / build。
- 下载记录（开发态 curl 实测）：新增默认 101；无路径推进 → `promoted=0` 且原因「转为「待归档」时，必须填写已下载路径」；
  相对路径被拒并说明不是绝对路径；改绝对路径后 `promoted=1`，详情 102，可归档池只含该条；
  统计 `{"total":1,"pending":0,"downloaded":1,"archived":0}`；删除后统计归零、磁盘文件仍在。
- 字典/字段/作者/目录（M2/M3 实测结论）不变：下拉一律走 `GET /api/dictionaries/options`；
  扩展字段只挂 201–205 与 606；作者删除手动级联并写日志；同类型主目录唯一。
- 桌面形态与数据目录不变：开发态数据库 `build/data/se-manager.db`，打包后与 exe 同目录（ADR 0004）。

## 结构债

- `structure_scan.py --compare .structure-baseline.json`：无新增 >800 行文件（仍只有 `docs/design/build.mjs`）。
- 前端列表页仍有 5 行级重复样板（`void load(false)`、分页脚、首项选中）；M4 未抽 `composables/usePagedList` /
  `PagerFooter`，页面靠拆组件控制行数（`DownloadListView` 拆出详情弹窗后才过 `max-lines`）。
- `DictionaryView.vue` 约 315 行（ESLint `max-lines` 不计空行所以通过），继续加功能前先拆组件。
- 测试函数需拆「播种 helper + 断言用例」。

## 阻塞与风险

- A-1（403 日志目录类型）、A-3（删资源是否删磁盘文件）、A-4（未登记文件扫描深度）仍未确认，影响 M5/M6，
  见 `docs/plan/open-questions.md`；403 目录类型已在迁移里补齐，A-1 只剩「删除日志时是否清目录」待定。
- `resource.file_type_id` 只在保存时按磁盘形态判定一次，文件后续变动不会自动刷新——R-022 的「自动维护」
  目前是保存时机语义，M5 归档时需复核。
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态 `pnpm dev`。

## 下一步

1. 展开 `docs/plan/tasks/M5.md`（归档：可归档池 → 目录扫描 → 归档确认清单 → 逐条编辑 → 资源落库）；
2. M5 开工先处理前端分页样板（`usePagedList` / `PagerFooter`），再写归档页面；
3. Element Plus 升级时回归 `src/styles/element-theme.css` 的变量映射。
