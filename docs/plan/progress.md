# 进度

> **重写，不追加。上限 120 行。** 当次明细写 `log/Mx.md`。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M3 导入校验统一（第 3 / 7）
- 当前任务：等 `tasks/M3.md` 展开后从 S1 开工
- 上次更新：2026-10-27 23:3x（M2 全部 22 个任务完成）

## 已完成

- M1 编号唯一性地基（14 任务）：唯一索引 `idx_resource_code_unique`、启动自检 `ensure_unique_codes`、
  `note_code` 推进序列、导入合并规则、409 冲突语义。
- M2 破坏性写入安全（22 任务）：
  - 归档全量预校验 `archive/application/precheck.py` + `POST /api/archive/precheck`；
  - 覆盖归档改「同事务 + `.trash-` 暂存」，写入失败整批回滚并把旧文件搬回原位；
  - 删作者连带删除数据目录内文件（`author/application/deletion.py`），确认框展示将删一级/二级/文件数。
- 计划落盘（九份文件）；36 项问题 + 1 项缺口编号为 R-001…R-037；10 条待确认锁定为 D-04…D-13。
- 门禁基线：后端 192 用例、前端 63 用例、ruff/mypy/import-linter/体积预算全绿。

## 未决 / 阻塞

- **409 的 HTTP 入口不存在**：`ResourcePayload` 不接受 `code`，编号一律系统分配（D-06 禁止改号），
  所以「POST 重复 code 得 409」只能在 application 层验证。要补 HTTP 路径等于开新入口，未做。
- 本机 `.venv/Scripts/python.exe` 与中文路径不兼容（`Cannot read pyvenv.cfg`），`.venv` 里的
  `ruff.exe`/`lint-imports.exe` 也跑不起来；验证改用基础解释器 + `PYTHONPATH`，ruff 用 ASCII 目录的副本。
  **`pnpm check` 在本机因此无法直接跑通**，需要用户在自己环境确认一次。
- 覆盖归档的「预检通过但执行中途失败」只回滚文件与库行，**不给用户逐条原因**（`aborted` 之外的失败仍走 `errors`），
  M3 之后若要展示需另开任务。

## 下一步

1. 用 `chunked-dev-plan` 展开 `tasks/M3.md`（导入校验统一），核对 M2 新落的
   `archive/application/precheck.py` 与 `impexp/application/preflight.py` 能否共用校验层（这是 M3 的核心问题）。
2. M3 必须解决「同一份校验规则两处实现」：现在归档走 `precheck`、导入走 `preflight`，字段口径靠人肉同步。
3. 顺手确认 M2 引入的 `staging.py`/`deletion.py` 是否有重复的「路径是否在数据目录内」判断可合并。

## 活跃偏离

- D-01：唯一索引换名 `idx_resource_code_unique`
- D-02：M2 不等 M3 的校验层，直接复用 `resource/application/validation.py`
- D-04：不自动改号（原 A-01 方案作废），存量重复 = 拒绝启动
- D-06：R-037 移出范围，编号不可修改
- D-08：删作者连带删磁盘文件（M2-S4 已落地）
- D-09：导入覆盖「留空即清空」（M3-S4）
- D-13：资源列表不做列头排序，R-012 缩为筛选 + 批量删除
