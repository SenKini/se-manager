# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 `plan.md`。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | — |
| M2 字典与扩展字段 | 已完成 | S1 字典树 / S2 写与删除校验 / S3 字典页 / S4 字段定义 CRUD / S5 字段页与资源扩展值 / S6 下拉统一与汇合 | — |
| M3 作者与目录配置 | 已完成 | S1 作者 CRUD / S2 删除级联 / S3 目录与主目录 / S4 路径校验与目录选择 / S5 作者页与目录页 / S6 汇合 | 展开 M4 |
| M4 下载记录 | 未开始 | — | 展开 `tasks/M4.md` |
| M5 归档 | 未开始 | — | 待 M4；开工前确认 A-1/A-3/A-4 |
| M6 对账 | 未开始 | — | 待 M5 |
| M7 导入导出与日志中心 | 未开始 | — | 待 M5；顺序可能提前到 M6 之前 |

## 当前切片

- 里程碑：M3　切片：S6 汇合验收　状态：已完成（2026-10-25）
- M3 落盘：
  - 后端新增 `features/author/`（作者 CRUD、类型关联去重、删除预览与级联删除）与 `features/config/`
    （目录配置、主目录同类型唯一与切换、路径检查/创建、`get_main_dir`）；迁移 `0004_config_log_type.sql` 补 403 目录类型。
  - 原生目录选择 `pick_directory` + `POST /api/files/pick-dir`；`POST /api/configs/inspect-dir` 供表单实时校验。
  - 前端新增 `/authors`、`/configs` 两个页面与对应弹窗；资源表单接入作者下拉与修正情况（字典 root_id=5）。
- 提交：M3 后端（S1–S4）→ M3 前端与文档（S5–S6）。

## 已验证的事实

- `pnpm check` 全绿：ruff format/check、mypy（81 files）、import-linter（4 契约）、`check_size`、
  pytest 65 passed、前端 typecheck / ESLint / Prettier / Vitest（6 文件 17 例）/ build。
- 作者：名称必填；收藏状态 601/602/603；类型只接受 201–205 且去重；删除按
  `resource_extra → 二级 → 一级 → author_type → author` 手动级联，日志记录连带条数。
- 目录：类型 401–404；同类型主目录唯一由部分唯一索引兜底；切换主目录后旧主目录自动降级；
  删除主目录被跳过并返回「主目录需先切换为普通目录才能删除」；无主目录时 `GET /api/configs/main` 返回 400
  `config_main_missing` 与中文提示。
- 汇合验收（开发态 curl，数据已清理）：新增作者→资源带 `author_name`→删作者后资源列表 total=0；
  两个归档目录设主/切主/删主/无主目录错误均符合预期。
- 桌面形态与数据目录不变：开发态数据库 `build/data/se-manager.db`，打包后与 exe 同目录（ADR 0004）。

## 结构债

- `structure_scan.py --compare .structure-baseline.json`：无新增 >800 行文件（仍只有 `docs/design/build.mjs`）。
- 前端列表页的 `void load(false)`、分页脚、`selectedId.value = data.roots[0]?.id ?? null` 仍是 5 行级重复（3 处以上）；
  M3 未抽 `composables/usePagedList` / `PagerFooter`，M4 开工时先处理，再继续加页面。
- `DictionaryView.vue` 约 315 行（ESLint `max-lines` 不计空行所以通过），继续加功能前先拆组件。
- 测试函数需拆「播种 helper + 断言用例」（M3 的 `test_author_api.py` 已按此处理）。

## 阻塞与风险

- A-1（403 日志目录类型）、A-3（删资源是否删磁盘文件）、A-4（未登记文件扫描深度）仍未确认，影响 M5/M6，
  见 `docs/plan/open-questions.md`；403 目录类型已在迁移里补齐，A-1 只剩「删除日志时是否清目录」待定。
- `resource.file_type_id` 只在保存时按磁盘形态判定一次，文件后续变动不会自动刷新——R-022 的「自动维护」
  目前是保存时机语义，M5 归档时需复核。
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态 `pnpm dev`。

## 下一步

1. 展开 `docs/plan/tasks/M4.md`（下载记录：列表/新增/状态、批量拒绝、与作者/类型下拉复用）；
2. M4 开工先抽前端分页与加载样板（`usePagedList` / `PagerFooter`），再写新页面；
3. Element Plus 升级时回归 `src/styles/element-theme.css` 的变量映射。
