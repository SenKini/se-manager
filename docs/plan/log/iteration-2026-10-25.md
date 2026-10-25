# 迭代轮日志（2026-10-25）

> 来源：用户提出的 12 条迭代需求（资源删除带文件、归档模式、数据库备份、日志排版、卡片、下载状态、
> 搜索、界面间隔、响应式、表格悬浮、设计语言、归档即预填资源新增）。

## 后端

- 删除资源带文件：新增 `apps/api/src/se_manager/features/resource/application/deletion.py`。
  `delete_resources(conn, ids, *, delete_files=True)` 级联删除二级与扩展值，再按资源 `file_path`
  删除数据目录（目录配置 402 主目录）内的文件/目录；越过数据目录、路径不存在、删除失败都进
  `files_skipped` 并给中文原因。接口返回 `{deleted, cascaded, skipped, files_deleted, files_skipped}`。
  `impexp/application/importing.py` 覆盖导入时传 `delete_files=False`。
- 归档模式：`archive/domain/models.py` 增加 `incremental` / `replace` 与 `normalize_mode`；
  `archive/application/replacement.py` 的 `drop_author_resources` 在事务内删除所选作者的全部一级资源；
  `execute_batch(..., mode=)` 返回 `mode` 与 `replaced`。覆盖模式缺作者返回 400。
- 归档预填字段：`ArchiveItemInput` 增加 `cover_path`、`correction_id`、`extras`，API 用 `ExtraPayload`
  逐条透传给 `create_resource`（一级与二级都支持）。
- 数据库备份：新增 `features/backup`（`GET /api/backups`、`POST /api/backups`），`VACUUM INTO`
  生成一致性快照，文件名 `se-manager_%Y%m%d_%H%M%S.db`（同秒加 `_1`）；目录优先 404 主目录，
  否则数据库同目录 `backups/`。
- 日志排版：`core/logfmt.py` 增加 `block(title, rows)` / `change(label, old, new)`；resource、download、
  author、dictionary、field、config、archive 的写日志全部改用它们；`log` 列表摘要取首行，超 100 字截断。
- 下载状态：创建/编辑接口移除 `download_status_id`（`extra=forbid` → 422），已归档记录编辑返回 400。
- 资源搜索：`resource` 的 list/export 增加 `author_id`、`date_from`、`date_to` 三个筛选条件。

## 前端

- 删除确认与结果提示展示「连带 N 条二级 / 删除文件 N 个 / 跳过文件 N 个」。
- 归档：`ArchiveItemDialog` 补齐资源表单字段（含封面选择、扩展字段、修正情况），
  `ArchiveFillBar` 提供增量/覆盖模式与批量填写，覆盖模式先确认「会删除该作者名下全部资源」。
- 目录配置页新增「数据库备份」对话框（列表 + 立即备份）。
- 下载表单状态改为只读文案；资源列表新增作者下拉与日期范围筛选；卡片封面 140px、标题两行、等高。
- 日志详情按行渲染（首行标题加粗）；全仓移除 `show-overflow-tooltip`。
- 字典/字段/归档扫描统一 `.workspace` + `.panel` 版式；`body overflow: hidden`，1180/900px 断点
  下不出现全局滚动条；弹窗 body 超长时内部滚动。

## 测试与验收

- 后端：`test_resource_delete_files.py`（5 例）、`test_backup_api.py`（3 例）、
  `test_archive_execute.py` 追加覆盖模式与预填字段（共 13 例）、资源按作者/日期筛选 1 例；
  下载与日志既有用例改为按操作流转与首行摘要。
- 前端：`backup-dialog.spec.ts`、归档覆盖模式校验、资源表单 606 类型显示等；12 文件 31 例。
- `pnpm check` 全绿：pytest 119 passed、mypy 139 files、前端 typecheck/lint/format/test。
- 开发态实测：备份文件 `se-manager_20261025_125601.db` 1,093,632 字节；删除资源返回文件清单；
  覆盖归档 `replaced` 计数正确；截图在 `build/artifacts/iter2/`。

## 已知边界

- 删除文件只处理数据目录内的路径（跨目录不删，避免误删用户文件）；归档覆盖会连带删除这些资源在
  数据目录内的文件。
- 备份文件不会自动清理。
- 归档条目弹窗与资源表单仍是两套实现，字段新增时两边都要改。

## 迭代 13：高度适配、批量填写弹窗、对账两层扫描（2026-10-25）

- 布局：`apps/web/src/styles/layout.css` 的 `.app` 改为 `height:100vh` +
  `grid-template-rows:minmax(0,1fr)` + `overflow:hidden`，`.rail`/`.main` 加 `min-height:0`，
  分页栏 `.pager` 加 `flex:none`；`apps/web/src/styles/element-theme.css` 的 `.el-dialog` 改 flex 纵向、
  `max-height:calc(100vh - 32px)`、`max-width:calc(100vw - 32px)`，header/footer 不收缩，body 内部滚动。
- 批量填写后端：resource/author 的 `application/commands.py` 各加 `batch_update_*`（只改传入字段、
  逐条跳过不存在项、单条 `block` 汇总日志），`api.py` 加 `POST /api/resources/batch` 与
  `POST /api/authors/batch`；`author/commands.py` 的字段归一化抽成 `_batch_fields` 压 C901。
- 批量填写前端：新增 `ResourceBatchDialog.vue`、`AuthorBatchDialog.vue`、`ArchiveBatchDialog.vue`；
  `ArchiveFillBar.vue` 只留模式 radio + 「批量填写」按钮；资源列表加 selection 列与 batchbar，
  作者 batchbar 加按钮；三者都是独立弹窗，留空不修改。
- 对账：`reconcile/infrastructure/scanner.py` 的 `scan_tree` 加 `max_depth`，`queries.py` 固定
  `SCAN_MAX_DEPTH=2`，第三层目录既不进入也不计入条目（扫描策略随后由迭代 14 改为按编号匹配）。
- 测试：后端加 resource/author 批量填写各 2 例、对账两层扫描 1 例（pytest 124 passed）；
  前端加 `tests/batch-dialogs.spec.ts` 4 例（13 文件 35 例）。`pnpm check` 全绿。
- 验收：1280x620 与 1000x600 截图无全局滚动、翻页栏可见；CDP 量到资源批量弹窗 520x311、
  归档条目弹窗 496 高且内容区滚动；开发态 e2e 批量填写资源与作者成功，日志为「批量填写资源/作者」。

## 迭代 14：对账按编号匹配、按二级资源决定是否进目录、去掉进度条（2026-10-25）

- 需求（用户原话）：「对账的进度条去掉／对账根据资源code进行匹配，没有二级资源的就不需要扫描二级目录」。
- 匹配：`features/reconcile/application/queries.py` 的 `collect` 只扫主目录的直接子项（`ENTRY_DEPTH=1`），
  每个条目按资源编号匹配（目录名即编号；单文件取文件名去扩展名），匹配不到再按 `resource.file_path` 回退；
  只有匹配到的资源在库里存在 `level=1` 的子资源时，才进入该目录再扫一层，层内条目按子资源编号或
  `file_path` / 文件名匹配。没有二级资源的目录不再向下扫描，内部文件既不计数也不报「未登记文件」。
- 结构：`collect` 拆成 `collect` + `_scan` + `_reporter`（单函数 ≤50 行），`repository.list_resources`
  的 SELECT 补 `level`；匹配 helper 为 `_code_index` / `_entry_code` / `_match_resource` / `_match_child`。
- 前端：`ReconcileRunView.vue` 删除两处 `el-progress`（不定进度条与 100%）和 `.progress` 样式，
  保留状态文字与「已扫描 / 已用 / 跳过目录」指标。
- 测试：`test_reconcile_api.py` 用 `test_reconcile_matches_entries_by_resource_code`、
  `test_reconcile_skips_second_level_when_resource_has_no_children`、
  `test_reconcile_checks_second_level_only_with_children` 替换旧的两层扫描用例（pytest 126 passed）。
- 验收（临时数据目录 8833）：只有一级资源的 `COMIC_000001/` 扫描 1 个条目、未登记为空；
  加入二级 `EPISODE_000001` 指向 `ch1.cbz` 后扫描 3 个条目，只有多余的 `cover.jpg` 报未登记。
- 需求条目：R-074。


## 迭代 15：目录扫描范围改为懒加载目录树（2026-10-25）

- 需求（用户 m10123 原话）：「目录扫描界面的扫描范围应该是一个懒加载的目录树，可以扫描子目录」。
- 后端：`GET /api/archive/subdirs` 增加可选 `path` 查询参数，不传时列归档主目录的直接子目录，
  传了则逐层下钻；返回 `{root, path, items}`，每项含 `name/path/entry_count/has_subdirs`。
  新增 `archive/domain/models.DirNode` 与 `archive/infrastructure/files.list_dir_nodes`
  （只列目录、不递归统计大小）；`list_dir_nodes` 与 `scan_directory` 共用 `_sort_key`。
  路径校验失败（相对路径、空路径、不存在、越界）统一转成 400；单个子目录不可读时跳过，
  指向归档主目录外的 junction/symlink 不进入目录树。`scan_scope` 规则不变，任意层级子目录都能扫描。
- 前端：`ArchiveScanView` 把一级子目录按钮列表换成 Element Plus `el-tree` 的 `lazy` + `load`；
  根节点加载后默认选中并扫描第一个子目录，点击节点切换扫描范围，点展开箭头加载下一层；
  切换范围先清空旧条目并禁用「下一步」，过期响应不覆盖新范围，加载失败用 `reject` 保留可重试状态；
  `api.listArchiveSubdirs(path?)`、`types.ArchiveSubdirListing` 与 `ArchiveSubdir.has_subdirs` 同步。
- 测试：新增 `apps/api/tests/test_archive_scan.py` 8 例（直接子目录、逐层下钻、越界 400、根路径、
  相对路径 400、文件/不存在 400、不可读子目录跳过、深层范围扫描）；新增
  `apps/web/tests/archive-scan.spec.ts` 6 例（首屏默认扫描、展开懒加载、切换清空并禁用下一步、
  过期响应不覆盖、加载失败可重试、空根目录）。
- 门禁：`pnpm check` 全绿（ruff format 212 files、ruff check、mypy 147 files、import-linter 4 kept、
  pytest 155 passed、前端 typecheck/ESLint/Prettier、Vitest 14 文件 45 例）。顺带修掉
  `version.py` 与两个 `package.json` 缺文件尾换行导致的格式门禁红灯。
- 开发态实测：`GET /api/archive/subdirs` 200 且返回 `path` 与 `has_subdirs`；传
  `D:/涩涩-待归档/动画` 200 返回下一层目录；`D:/nope` 400「目录必须在归档主目录内」。
  headless Edge 打开 `/archive/scan`：默认选中并扫描第一个子目录，展开「动画」加载下一层；
  截图 `build/artifacts/m10123-scan-tree.png`、`build/artifacts/m10123-scan-tree-expanded.png`、
  `build/artifacts/m10123-scan-child.png`（点选深层子目录后扫描到 4 个条目）。
- 文档：需求 `R-075`，进度归档段落同步。

## 维护轮 2：迁移整合、清理与结构基线（2026-10-25）

- 迁移整合：`0003_download_record_path.sql` 的 `path` 列并回 `0001_schema.sql`，`0004_config_log_type.sql`
  的 403 日志目录类型并回 `0002_seed.sql`，两个增量文件删除；新增 `migrations/incremental.sql`（唯一增量
  脚本、每次启动重跑、不写 `schema_migration`，当前只有 `PRAGMA foreign_keys = ON;`）。
- `core/migrations.py`：`apply_migrations` 跳过 `incremental.sql` 与已应用版本，最后 `_apply_incremental`
  无条件 executescript；`test_migrations.py` 重写为 5 例，其中 `test_incremental_runs_on_every_initialize`
  用临时目录验证「首次记版本、第二次返回空、增量仍执行」以及 `test_missing_migrations_dir_raises`。
- 文档同步：`AGENTS.md` 迁移三条、`README.md` 目录树、`docs/adr/0002` 决策 2/3 与后果、`constraints.md` C-20；
  `requirements.md` 的 403 矛盾项标为已解决，`open-questions.md` 的 A-1/A-3/A-4/A-6 标为已解决。
- 清理核查：`git ls-files` 356 个文件，scripts 与前端/后端 import 图无死文件（仅包 `__init__.py`、
  `__main__.py` 与 `main.ts` 入口无引用，属设计如此）；`features/field/application/errors.py`、
  `features/resource/domain/codes.py` 经复核均在用。删除陈旧 `apps/web/dist`、`build/tmp`、`build/*.log`、
  各类缓存与 `__pycache__`，保留 `build/data`、`build/artifacts`、`.venv`、`.pnpm-store`、`.pysite`。
- 结构去重：新增 `apps/web/tests/support/fixtures.ts`（`dictNode` / `resourceTypeNode` / `RESOURCE_TYPES`），
  `author-view`、`download-view`、`dictionary-view`、`archive-view`、`config-view`、`batch-dialogs` 六个测试
  删掉各自的字典节点字面量；`reconcile-view` / `resource-form` 因 `vi.hoisted` 提升限制保留内联。
- 结构基线刷新：`structure_scan.py . --baseline .structure-baseline.json` 后 `--compare` 退出码 0；
  剩余「重复块」条目经人工核对均为 `.vue` 模板 5 行窗口假阳性（如 `:key="option.id"`、`</el-button>`），
  `AuthorListView` 与 `AuthorDeleteDialog` 的 preview 重复同属窗口跨组件误报。
- 门禁：后端 pytest 126 passed；前端 13 文件 35 例、typecheck/ESLint/Prettier 全绿。

## 修正（用户反馈三项）

- 归档前二次确认：归档改成「预填写的资源新增」后，`ArchiveReviewView` 点「开始归档」直接落库，风险等于批量删除。
  新增 `apps/web/src/features/archive/confirm.ts`（`confirmArchive(mode, rows)`）按模式给出不同文案（覆盖模式明确
  会删除作者名下全部一级资源），新增 `apps/web/src/features/archive/mapping.ts` 把 `toInput` 从页面抽出以守住 300 行；
  `submit()` 在调用 `executeArchive` 前 await 确认，取消即返回。
- 编号前缀大小写：`resource/application/codes.py` 的 `prefix_for_type` 原先 `.upper()`，导致 606 剧集的 key `episode`
  生成的编号变成 `EPISODE_000001`，与库内既有的 `episode_*` 不一致。改为返回 key 原样（`str(row["key"])`），
  `0002_seed.sql` 的 606 已是 `episode`；新增测试 `test_child_code_prefix_keeps_key_casing` 断言 `episode_000001`。
  实测临时服务：父 `ANIME_000001` 下新增二级得到 `episode_000001`；dev 库既有 758 条 `episode_*` 继续按序补号。
- 字典操作列换行：`DictionaryView` 的列宽调整为 selection 40 / key 104 / value 104 / 标签 min 120 / 属性 72 / 子项 52 /
  操作 192，「改标签 新增二级 删除」三个按钮同处一行且完整可见（原先 168px 时折行且删除被裁）。
- 文档：`AGENTS.md` 代码约定补「归档执行前必须二次确认」与「编号前缀取 `resource_type.key` 原样、无 key 用 OTHER」。

## 修正（m09762 / m09794 / m09550）

- 勾选级联：`ArchiveReviewTable` 给 `el-table` 加 `:tree-props="{ children: '__no_children__' }"`。
  Element Plus 见到 `row-key` 与 `children` 会把子条目当树节点，勾父行级联勾子行，
  `toInput` 再把子行当一级条目提交，导致同一源路径归档两次。新增回归测试断言「已选 1 项」。
- 别名与扩展字段：后端 `writer._create_child` 已传 `alias/extras`；前端链路补测试，
  断言 `executeArchive` 的 `children[0]` 带 `alias='第1话'`、`extras=[{field_id:706,value:'01'}]`。
  浏览器 CDP 实测资源编辑：`/resources/4760/edit` 改别名保存后 API 回读一致。
- 根因补充：用户运行的是 21:02 打包的 `C:\Users\SenKini\工具\se-manager\se-manager.exe`，
  不含本轮改动；开发态服务才是最新代码。本轮结束后重新打包覆盖该 exe。
- 维护：`blankToNull` 移到 `apps/web/src/lib/text.ts`；新增 `features/archive/useArchiveOptions.ts`，
  去掉 `ArchiveReviewView` 里的选项加载样板。
- 门禁：`pnpm check` 全绿（pytest 147、前端 39 例）。
