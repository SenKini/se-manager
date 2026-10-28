# 进度

> **重写，不追加。上限 120 行。** 当次明细写 `log/Mx.md`。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M7 文案与一致性收口（第 7 / 7）
- 当前任务：等 `tasks/M7.md` 展开后从 S1 开工
- 上次更新：2026-10-28（M6 全部 30 个任务完成，R-014/015/016/017/030/031/036 落地）

## 已完成

- M1 编号唯一性地基（14 任务）：唯一索引 `idx_resource_code_unique`、启动自检 `ensure_unique_codes`、
  `note_code` 推进序列、导入合并规则、409 冲突语义。
- M2 破坏性写入安全（22 任务）：归档全量预检 + `POST /api/archive/precheck`；覆盖归档改「同事务 + `.trash-` 暂存」，
  写失败整批回滚并搬回旧文件；删作者连带删数据目录内文件。
- M3 导入校验统一（20 任务）：`resource/application/checks.py` 成为唯一规则来源（`validation.py` 只是抛异常壳）；
  `impexp/application/preflight.py` 拆成 `preflight/` 包（parse/context/common/resource/download/author）；
  三类导入都复用各自领域层的 `normalize_*`；写入失败返回 `details.backup`，前端提示已生成备份。
- M4 筛选 / 导出 / 列表能力（26 任务）：`resource/infrastructure/filters.py` 成为列表与导出唯一的 WHERE 来源；
  批量删除与「全选当前筛选结果」接 `lib/chunk.ts` / `lib/selectAll.ts`；卡片封面端点 `GET /resources/{id}/cover`。
- M5 前端稳健与只读态（26 任务）：四个新逻辑落点 `archive/useArchiveResult.ts`、`archive/useUnsavedGuard.ts`、
  `components/DateField.vue`、`lib/formErrors.ts` + `lib/confirm.ts`；103 只读、空选不再等于全选、失败项保留。
- M6 归档与层级规则（30 任务）：`checks.child_issues` 的 `parent_file_type` 成为「单文件不产二级」唯一规则来源；
  `files.list_entries`（只扫一层）让下载来源目录能拆二级；二级作者逐条可选（`PlannedChild` 之外的前端接线）；
  `writer._plan_child` 改二级按自身编号命名并带逆序改名回滚；`files.prune_empty_dir` 清理搬空的源目录；
  失败项在清单行内标「失败 / 移除」。
- 计划落盘（九份文件）；36 项问题 + 1 项缺口编号为 R-001…R-037；10 条待确认锁定为 D-04…D-13，
  未决追加 Q-11…Q-19（Q-15/Q-16 属 M5，Q-17/Q-18/Q-19 属 M6）。
- 门禁基线：后端 234 用例、前端 116 用例、ruff/mypy/import-linter/体积预算全绿。
- 当前水位（M6 收尾）：后端 251 用例、前端 126 用例，十道门禁全绿。

## 未决 / 阻塞

- **409 的 HTTP 入口不存在**：`ResourcePayload` 不接受 `code`，编号一律系统分配（D-06 禁止改号），
  所以「POST 重复 code 得 409」只能在 application 层验证。要补 HTTP 路径等于开新入口，未做。
- 本机 `.venv/Scripts/python.exe` 与中文路径不兼容（`Cannot read pyvenv.cfg`），`.venv` 里的
  `ruff.exe`/`lint-imports.exe` 也跑不起来；验证改用基础解释器 + `PYTHONPATH`，ruff 用 ASCII 目录的副本。
  **`pnpm check` 在本机因此无法直接跑通**，需要用户在自己环境确认一次。
- Q-11（R-005 只拦导入预检、不拦手工编辑）与 Q-12（导入更新下载记录时空状态继承库中值）按建议默认执行，
  若用户否决：Q-11 只影响 `resource/application/checks.py` 的调用点，Q-12 要回退 `preflight/download.py::_status_id`。
- 预算余量吃紧的文件：`archive/application/commands.py` 299 行（只剩 1 行，再往里加东西必须先拆）；
  `resource/infrastructure/repository.py` 已由 295 降到 **267**（M6 拆走筛选后实测，旧数字作废）；
  `resource/application/commands.py` 已由 293 降到 280（S1 把规则挪去了 `checks.py`）；
  `writer.py` 134 → 181、`checks.py` 140 → 159（M6 的二级改名与 `parent_file_type` 规则）。

## 下一步

1. 按 `tasks/M7.md` 开工：R-025/R-028/R-029/R-033 + 文档同步。
2. M6 留到 M7 的口径：归档侧说「单文件一级资源不能包含二级条目」、资源侧说「单文件资源不能包含二级资源」，
   语义相同字面不同，两条既有断言各锁一句，统一时要一起改。
3. 预算：`archive/application/commands.py` 只剩 1 行余量，M7 若动归档编排先拆 `labels.py` 或提新模块。
4. M7 开工顺序建议：先 `lib/clipboard.ts` + `reconcile/collectPaths.ts` + `reconcile/scopeNote.ts`（三个新文件，不动语义），
   再动 `ReconcileResultView.vue:159` 的按钮文案与范围（Q-20 定「当前分类全部」）；字典页按钮「新增三级」单独一批。

## 活跃偏离

- D-01：唯一索引换名 `idx_resource_code_unique`
- D-02：M2 不等 M3 的校验层，直接复用 `resource/application/validation.py`（M3 已把它收口到 `checks.py`）
- D-04：不自动改号（原 A-01 方案作废），存量重复 = 拒绝启动
- D-06：R-037 移出范围，编号不可修改
- D-08：删作者连带删磁盘文件（M2-S4 已落地）
- D-09：导入覆盖「留空即清空」（M3-S4 已落地并写明文案）
- D-13：资源列表不做列头排序，R-012 缩为筛选 + 批量删除
