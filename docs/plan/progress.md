# 进度

> **重写，不追加。上限 120 行。** 当次明细写 `log/Mx.md`。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M6 归档与层级规则（第 6 / 7）
- 当前任务：等 `tasks/M6.md` 展开后从 S1 开工
- 上次更新：2026-10-28（M5 全部 26 个任务完成；M6 任务表已展开，未动代码）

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
- 计划落盘（九份文件）；36 项问题 + 1 项缺口编号为 R-001…R-037；10 条待确认锁定为 D-04…D-13，
  未决追加 Q-11…Q-19（Q-15/Q-16 属 M5，Q-17/Q-18/Q-19 属 M6）。
- 门禁基线：后端 234 用例、前端 116 用例、ruff/mypy/import-linter/体积预算全绿。

## 未决 / 阻塞

- **409 的 HTTP 入口不存在**：`ResourcePayload` 不接受 `code`，编号一律系统分配（D-06 禁止改号），
  所以「POST 重复 code 得 409」只能在 application 层验证。要补 HTTP 路径等于开新入口，未做。
- 本机 `.venv/Scripts/python.exe` 与中文路径不兼容（`Cannot read pyvenv.cfg`），`.venv` 里的
  `ruff.exe`/`lint-imports.exe` 也跑不起来；验证改用基础解释器 + `PYTHONPATH`，ruff 用 ASCII 目录的副本。
  **`pnpm check` 在本机因此无法直接跑通**，需要用户在自己环境确认一次。
- Q-11（R-005 只拦导入预检、不拦手工编辑）与 Q-12（导入更新下载记录时空状态继承库中值）按建议默认执行，
  若用户否决：Q-11 只影响 `resource/application/checks.py` 的调用点，Q-12 要回退 `preflight/download.py::_status_id`。
- 预算余量吃紧的文件：`resource/application/commands.py` 293 行、`resource/infrastructure/repository.py` 295 行
  （M4 若往这两处加参数必须先拆）。

## 下一步

1. 按 `tasks/M6.md` 从 **S1 单文件不开二级（T601）** 开工：规则只写进 `checks.py` + `validation.py`，
   `resource/application/commands.py`（293 行，只剩 7 行）只换成一行调用；归档侧已有三道拒绝，**只补用例不改代码**。
2. S2 之前先建 `files.list_entries`（只扫一层）：`/archive/subdirs` 只列子目录且强制在归档主目录内，
   `/archive/scan` 同理，都取不到下载记录路径下的条目。不要复用 `scan_directory`（`_tree_size` 会深扫整棵子树）。
3. S4 改 `writer.py` 的二级命名（D-05）时记住两个坑：默认标题必须用**改名前的**路径推，`archive_one` 的
   `move_back` **不还原已改的文件名**（改名要自带逆序回滚）；`test_archive_execute.py:184` 的 `01.mp4` 断言会必挂。
4. 遗留口径：Q-17（空源目录只清一层 + 主目录受保护）、Q-18（失败项在清单行内移除）、
   Q-19（改名撞同名则整条回滚）按建议默认执行。

## 活跃偏离

- D-01：唯一索引换名 `idx_resource_code_unique`
- D-02：M2 不等 M3 的校验层，直接复用 `resource/application/validation.py`（M3 已把它收口到 `checks.py`）
- D-04：不自动改号（原 A-01 方案作废），存量重复 = 拒绝启动
- D-06：R-037 移出范围，编号不可修改
- D-08：删作者连带删磁盘文件（M2-S4 已落地）
- D-09：导入覆盖「留空即清空」（M3-S4 已落地并写明文案）
- D-13：资源列表不做列头排序，R-012 缩为筛选 + 批量删除
