# 架构

> 只写「后续任务必须遵守」的。教科书内容不写。骨架现状见 README / AGENTS.md；分层强制见 `pyproject.toml` 的 import-linter 契约。

## 模块边界

后端每个业务模块一个 feature（`apps/api/src/se_manager/features/<name>/`），四层固定：`domain`（纯模型与规则）/ `application`（用例、事务、校验）/ `infrastructure`（SQL）/ `api.py`（HTTP 适配）。

| 模块 | 职责 | 不许做什么 |
|---|---|---|
| `features/dictionary` | `resource_type` 三级树 CRUD、删除引用校验、按大类取选项 | 不许写死字典 id 之外的文案；不许碰 resource 表 |
| `features/field` | `resource_type_field` CRUD、type 变更兼容校验、批量删 | 不许直接查 `resource_extra` 的写路径（只读校验） |
| `features/resource` | 资源 CRUD、两级层级、编号分配、扩展值读写、查看、级联删除 | 不许自己移动/改名磁盘文件（交给 `features/archive`） |
| `features/author` | 作者与 `author_type` | 不许把 `download_record.author` 当作者 |
| `features/download` | 下载记录 CRUD、状态单向流转、批量推进 | 不许自己归档；只暴露「推进到 102」用例 |
| `features/archive` | 两种来源的归档编排、二级勾选、文件移动与改名 | 不许在校验前移动文件；不许跳过事务 |
| `features/config` | 目录配置、主目录唯一、路径校验 | 不许在别处硬编码目录路径 |
| `features/reconcile` | 只读扫描与差异分类、进度与中断 | 不许任何写业务表的动作 |
| `features/log` | 日志写入（供其它模块调用）与查询/导出 | 不许改/删日志；查询以外不写 |
| `features/backup` | 主动备份数据库（`VACUUM INTO`）并列出备份文件 | 备份目录优先 404 主目录，否则数据库同目录；日志只记结果 |
| `features/impexp` | 三类对象的 xlsx 模板、导出、导入预检与写入 | 不许自己造第二套校验（复用各模块 application 校验） |

前端同构：`apps/web/src/features/<name>/{api.ts, routes.ts, pages/, components/}`；跨模块复用的表格、弹窗、字典下拉、扩展字段渲染放 `apps/web/src/components/`，设计 token 只在 `src/styles/tokens.css`。

界面统一用 Element Plus（全量引入）：列表 `el-table` + `el-pagination`、表单 `el-form`/`el-input`/`el-select`/`el-date-picker`、弹窗 `el-dialog`、提示 `el-alert`、标签 `el-tag`、导航 `el-menu`。组件库主题映射集中在 `apps/web/src/styles/element-theme.css`（`--el-color-*`、表头/行高、菜单激活态），页面只写布局类；不在 feature 内复制组件库样式，也不手写等价控件。

## 数据流

`Vue 页面 → features/<n>/api.ts → /api/<n> → features/<n>/api.py → application 用例（校验+事务+写日志）→ infrastructure/repository → core.db`

需要特别说明的节点：
- **事务**：`core.db.Database.session()` 的 contextmanager 是用例的事务边界，一个用例一个连接一个事务；仓储不自开事务。
- **归档**：`archive.application` 调 `resource.application` 分配编号（同一事务内）、`core` 的文件操作、`download.application` 改状态、`log` 写日志。文件移动不可回滚，所以顺序固定为「校验 → 编号 → 移动 → 写库 → 提交」，移动后任何异常都必须把文件移回。`mode=replace` 时先用 `replacement.drop_author_resources` 删掉所选作者名下的全部一级资源（含数据目录内文件），再走同样的编排；归档条目本身可以携带资源字段（`cover_path`、`correction_id`、`extras`），等于「预填写的资源新增」。
- **对账**：后台线程扫描（不阻塞 HTTP），进度写内存状态，取消用 `threading.Event`；结果只落内存与导出，不写表。
- **下拉与扩展字段**：所有下拉（资源类型、修正情况、下载状态、作者类型）统一读 `GET /api/dictionaries/options?root_id=`，不再有大类专用端点；资源表单的扩展字段由 `GET /api/fields?type_id=` 动态渲染，保存时整组提交 `extras`，后端按 `applicable_definitions`（自身类型优先、再祖先链）校验字段归属与值类型。
- **导入导出**：导出走各模块 application 的 `export_rows`/`code_index` 再拼成 xlsx（`core/xlsx.py` 写表）；导入先在只读会话里 `preflight.parse` 逐行校验（引用经 `impexp.application.lookups` 解析），有错整批拒绝，通过后在单事务里按 code/name/url 匹配调用各模块的 create/update，覆盖模式先 `VACUUM INTO` 备份数据库、最后删掉文件中缺失且未被本次触碰的记录。
- **删除资源**：`resource.application.deletion` 先删扩展值与二级，再删资源行，同时删除数据目录（402 主目录）内的文件/目录；目录外的路径一律跳过并记原因，导入覆盖模式传 `delete_files=False`，避免导入动作搬动磁盘。
- **备份**：`features/backup` 用 SQLite `VACUUM INTO` 生成一致性快照，优先写「备份」主目录（404），未配置时写数据库同目录的 `backups/`；不改动业务表，只追加一条日志。
- **前端**：Pinia 只放跨页状态（当前筛选、字典缓存）；每页自己的表单状态留在组件里。

## 关键实体

| 实体 | 关键字段 | 备注 |
|---|---|---|
| `resource` | code, title, alias, type_id, author_id, correction_id, parent_id, level, date, file_path, cover_path, file_type_id, remark | 两级：level 0/1；二级 parent_id 指向一级 |
| `resource_extra` | resource_id, field_id, value(TEXT) | 值类型由 `resource_type_field.type` 决定 |
| `resource_type_field` | type_id, key, label, type, sort_order | key 在 type 内唯一 |
| `resource_code_sequence` | prefix(PK), last_serial | 只增；首现按现存最大号补算 |
| `resource_type` | id, parent_id, key, value, label | 三级树；资源编号前缀取 key |
| `config` | path, type_id, is_main | 同类型主目录唯一（部分唯一索引） |
| `download_record` | url, author(文本), type_id, date, unzip_code, extraction_code, download_status_id, remark, path | path = 已下载路径（0003 迁移新增） |
| `author` / `author_type` | name, favorite_status_id, deadline, remark / author_id, type_id | author_type 对 (author,type) 唯一 |
| `log` | time, type(级别), content | 只追加；改前/改后写在 content 里 |

## 不变量

- I-01 编号全局唯一、只增不复用；分配必须在写资源的事务内完成，失败不消耗流水号。
- I-02 每个写操作都要落一条日志；数据变更日志必须带改前/改后值（批量至少逐条记 id+code）。
- I-03 跨表写操作（归档、主目录切换、级联删除、导入整批）单事务；批量条目之间互不影响（下载记录批量推进例外，整批拒绝）。
- I-04 同一目录类型下 `is_main=1` 唯一；切换主目录必须同事务先清旧值。
- I-05 二级资源必须挂在 level=0 的父资源下，其 `file_path` 必须位于父资源目录内。
- I-06 扩展值必须能被字段定义的类型解析（text/date/number），否则拒绝写入。
- I-07 归档成功后下载记录为 103 且与资源无关联；失败保持 102 且不产生资源行。
- I-08 对账不写任何业务表；导出/查询可以，修复不行。
- I-09 字典取值一律读表，代码里只允许出现固定 id 常量（101/102/103、401/402/404 等）。
- I-10 所有时间写入前统一格式化为 `YYYY-MM-DD HH:MM:SS`；所有路径入库前规范化为绝对路径。
- I-11 列表查询必须走已有索引（`idx_resource_*`、`idx_download_*`、`idx_log_time`），万级数据下分页 <500ms。