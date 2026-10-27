# 架构

> 只写「后续任务必须遵守」的。现状事实（已核对代码），不是设想。

## 模块边界（本轮会动的）

| 模块 | 职责 | 不许做什么 |
|---|---|---|
| `core/migrations.py` | 按文件名顺序跑基础迁移，然后每次启动重跑 `incremental.sql` | 不写业务概念；数据修复必须幂等且不阻断启动 |
| `features/resource/application/codes.py` | 编号分配：`allocate_code`（自增）/ `peek_code`（预览）/ `_max_existing_serial`（首次补算） | 不直接写 `resource` 表 |
| `features/resource/application/commands.py` | 资源写用例：校验 → 编号 → 落库 → 日志 | 不自己拼 SQL 之外的绕过校验入口 |
| `features/resource/application/validation.py` | 类型/引用/根级校验（`ensure_type`/`ensure_references`/`ensure_root_type`） | 不做写操作 |
| `features/impexp/application/preflight.py` | 解析 xlsx → `Parsed`（行数据 + 错误清单），只读 | 不得写库；不得与写入各写一套规则 |
| `features/impexp/application/importing.py` | 预检通过后单事务写入，覆盖模式先备份 | 不得绕过 `resource_commands` 直接 INSERT |
| `features/archive/application/commands.py` | 归档编排：replace 先 `replacement.drop_author_resources` 再逐条 `_run_items` | 不得在校验前动数据（H4 就是这里） |
| `features/archive/application/writer.py` | 编号 → `files.move_into` → 建一级 → 建二级，失败回滚文件 | 二级命名规则集中在此，别散到前端 |
| `apps/web/src/features/*/pages` | 页面编排 | 不直连 fetch，走各自 `api.ts` |

## 数据流

**资源导入**：`POST /api/impexp/import` → `importing.execute` → `preflight.parse`（只读）→ 覆盖模式 `VACUUM INTO` 备份 → 单事务 `_import_resources` → 逐行 `resource_commands.create_resource(code=...)` / `update_resource` → 写汇总日志。
关键节点：**显式 `code` 从预检到落库全程只做格式校验，没有唯一性校验，也没有推进 `resource_code_sequence`** —— 这是 H1/H6 的共同缺口。

**归档执行**：`POST /api/archive/execute` → `commands.execute_batch` → （replace）`replacement.drop_author_resources` 单独事务删旧 → `_run_items` 逐条独立事务 `_archive_download`/`_archive_scan` → `writer.archive_one`（`allocate_code` → 搬文件 → 建记录，失败搬回）。
关键节点：删除发生在任何条目校验之前，且不与写入同事务 —— H4。

**导出**：`GET /api/impexp/export` → `exporting.export_file` → 按 kind 分派 → 资源走 `resource_queries.export_rows`（**已支持 author_id/date**）但 API 层没有这两个参数、`_resource_table` 也没透传 —— H2 只是三处接线断了。

## 关键实体

| 实体 | 关键字段 | 备注 |
|---|---|---|
| `resource` | `id, code, title, parent_id, level, type_id, author_id, correction_id, date, file_path, file_type_id, cover_path, remark` | `code` 目前只有**普通索引** `idx_resource_code`；`0001_schema.sql` 冻结，唯一索引只能另起名在增量脚本建 |
| `resource_code_sequence` | `prefix, last_serial` | 删除不复用；首次出现按现存最大号补算 |
| `config` | `path, type_id, is_main` | 401 归档 / 402 资源 / 403 日志 / 404 备份；同类型唯一主目录有部分唯一索引兜底 |
| `download_record` | `url, path, download_status_id` | 101→102→103 单向；103 只读（`download/application/commands.py:107`） |
| `archive` 条目输入 | `ArchiveItemInput / ArchiveChildInput` | 二级的作者字段当前在 `ChildItemDialog.vue` 被 `show-author=false` 隐藏 |

## 不变量

- **I-01 编号唯一**：`resource.code` 全局唯一由「数据库唯一索引 + `allocate_code` 自增 + 显式 `code` 推进序列」三者共同保证，任何一条缺失都不算完成。
- **I-02 预检=写入规则**：预检与写入调用同一批校验函数；预检通过后写入不得因业务规则失败（磁盘 I/O 除外）。
- **I-03 破坏性操作先校验后动手**：覆盖归档/覆盖导入/删除作者必须在同一事务内「先全量校验 → 再删除 → 再写入」，失败整体回滚。
- **I-04 写操作必留日志**：走 `core/logfmt.py` 的 `entry/field/changed/ref/display`，不手写文案。
- **I-05 二级只属于目录型一级**：一级 `file_type_id` 为文件时不产生二级，后端与前端双拦。
- **I-06 编号不可修改**：`code` 一经分配即固定（D-06）；归档生成时磁盘文件名必须等于该资源编号（一级、二级都是，D-05），不存在「改编号改文件名」这类需求。
- **I-07 筛选参数同源**：列表与导出使用同名 query 参数（`type_id/keyword/author_id/date_from/date_to/correction_id`），新增筛选只加一处语义。
- **I-08 前端列表页 300 行红线**：新增筛选/排序/批量条必须落到 `apps/web/src/features/<x>/components/` 子组件，不在页面里长。

## 已知风险点（改的时候会踩）

- `preflight.py` 293 行、`repository.py` 295 行、`ResourceListView.vue` 299 行，都只剩个位数余量（C-20–C-22）。
- `archive/application/replacement.py` 目前是「删完就走」的 33 行小模块，改成两阶段后它会变成预检+删除+恢复三件事，需要拆文件。
- 前端测试用 `apps/web/tests/support/` 的现成 harness，别新造一套。
