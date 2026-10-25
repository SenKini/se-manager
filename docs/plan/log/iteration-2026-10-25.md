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
