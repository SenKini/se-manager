# 进度

> **重写，不追加。上限 120 行。** 当次明细写 `log/Mx.md`。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M4 筛选 / 导出 / 列表能力（第 4 / 7）
- 当前任务：等 `tasks/M4.md` 展开后从 S1 开工
- 上次更新：2026-10-27 23:5x（M3 全部 20 个任务完成）

## 已完成

- M1 编号唯一性地基（14 任务）：唯一索引 `idx_resource_code_unique`、启动自检 `ensure_unique_codes`、
  `note_code` 推进序列、导入合并规则、409 冲突语义。
- M2 破坏性写入安全（22 任务）：归档全量预检 + `POST /api/archive/precheck`；覆盖归档改「同事务 + `.trash-` 暂存」，
  写失败整批回滚并搬回旧文件；删作者连带删数据目录内文件。
- M3 导入校验统一（20 任务）：`resource/application/checks.py` 成为唯一规则来源（`validation.py` 只是抛异常壳）；
  `impexp/application/preflight.py` 拆成 `preflight/` 包（parse/context/common/resource/download/author）；
  三类导入都复用各自领域层的 `normalize_*`；写入失败返回 `details.backup`，前端提示已生成备份。
- 计划落盘（九份文件）；36 项问题 + 1 项缺口编号为 R-001…R-037；10 条待确认锁定为 D-04…D-13，M3 追加 Q-11/Q-12。
- 门禁基线：后端 222 用例、前端 65 用例、ruff/mypy/import-linter/体积预算全绿。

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

1. 用 `chunked-dev-plan` 展开 `tasks/M4.md`（筛选 / 导出 / 列表能力），先核对 `impexp/api.py` 三处接线与
   `resource/api.py` 现有参数，别在 293/295 行的两个文件里加代码。
2. M4 的关键是「按当前筛选导出」= 列表与导出共用同一套筛选参数，注意 D-13（不做列头排序）。
3. 顺手确认 M3 抽出的 `checks.py` 是否能直接给 M4 的批量删除复用（删除前的引用校验）。

## 活跃偏离

- D-01：唯一索引换名 `idx_resource_code_unique`
- D-02：M2 不等 M3 的校验层，直接复用 `resource/application/validation.py`（M3 已把它收口到 `checks.py`）
- D-04：不自动改号（原 A-01 方案作废），存量重复 = 拒绝启动
- D-06：R-037 移出范围，编号不可修改
- D-08：删作者连带删磁盘文件（M2-S4 已落地）
- D-09：导入覆盖「留空即清空」（M3-S4 已落地并写明文案）
- D-13：资源列表不做列头排序，R-012 缩为筛选 + 批量删除
