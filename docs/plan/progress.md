# 进度

> **重写，不追加。上限 120 行。** 当次明细写 `log/Mx.md`。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M7 文案与一致性收口 —— 计划内 7 个里程碑（M1–M7）全部收尾
- 当前任务：无（T701–T716 全部完成），等用户验收；本仓库没有排 M8
- 上次更新：2026-10-28（M7 收口：R-025 / R-028 / R-029 / R-033 + 需求文档与 `AGENTS.md` 同步）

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
- M7 文案与一致性收口（16 任务）：三个「不动语义」的新文件 `lib/clipboard.ts`、`reconcile/collectPaths.ts`、
  `reconcile/scopeNote.ts`；结果页复制按钮按当前分类命名并复制该分类全部（按后端 500 上限分页拉完），
  剪贴板失败只给中文提示、不再把 `DOMException` 上屏；字典页加 `DICT_DEPTH_ROOT/ITEM/SUB`、二级行按钮「新增三级」、
  弹窗标题「新增三级字典项」；`FieldGroupList` 改用 `RESOURCE_TYPE_ROOT_ID`；M6 遗留的「单文件一级资源不能包含
  二级条目」统一到 `checks.py` 的「单文件资源不能包含二级资源」；补两例后端锁现状（对账不按 `dir_type_id` 过滤资源、
  `scope` 的目录标签与类型标签口径），行为一行未改。
- 计划落盘（九份文件）；36 项问题 + 1 项缺口编号为 R-001…R-037；10 条待确认锁定为 D-04…D-13，
  未决追加 Q-11…Q-20（Q-20 在 M7 定为「复制当前分类全部路径」）。
- 门禁基线：后端 234 用例、前端 116 用例。
- 当前水位（M7 收尾）：后端 **253** 用例、前端 **143** 用例；后端 ruff format/check、mypy（161 files）、
  import-linter（4 契约 kept）、`scripts/check_size.py` 全绿，前端 vue-tsc / ESLint / Prettier / Vitest 全绿。

## 未决 / 阻塞

- **409 的 HTTP 入口不存在**：`ResourcePayload` 不接受 `code`，编号一律系统分配（D-06 禁止改号），
  所以「POST 重复 code 得 409」只能在 application 层验证。要补 HTTP 路径等于开新入口，未做。
- 本机 `.venv/Scripts/python.exe` 与中文路径不兼容（`Cannot read pyvenv.cfg`），`.venv` 里的
  `ruff.exe`/`lint-imports.exe` 也跑不起来；验证改用基础解释器 + `PYTHONPATH`，ruff 用 ASCII 目录的副本。
  **`pnpm check` 在本机因此无法直接跑通**，需要用户在自己环境确认一次。
- 同一台机器上 pytest 也会假失败，但根因不是解释器：沙箱下 `Path.mkdir(mode=0o700)` 建出的目录会被 ACL 锁死，
  之后列目录报 `PermissionError: [WinError 5] 拒绝访问`，而 pytest 的 `tmp_path` 恰好用 0o700。
  本地绕过办法：临时插件把 `os.mkdir` 的 mode 强制 0o777（`-p` 加载，不进仓库），并让 `--basetemp` 指向
  一次性新目录（复用旧目录会在 sessionfinish 的 `cleanup_dead_symlinks` 再炸一次）。CI 上不需要。
- Q-11（R-005 只拦导入预检、不拦手工编辑）与 Q-12（导入更新下载记录时空状态继承库中值）按建议默认执行，
  若用户否决：Q-11 只影响 `resource/application/checks.py` 的调用点，Q-12 要回退 `preflight/download.py::_status_id`。
- 预算余量吃紧的文件：`archive/application/commands.py` 299 行（只剩 1 行，再往里加东西必须先拆）；
  `resource/infrastructure/repository.py` 267、`resource/application/commands.py` 280；
  `reconcile/application/queries.py` 与 `archive/application/precheck.py` 都是 277（M7 只改文案，没涨）。

## 下一步

1. 计划内工作已全部完成：验收走一次 `pnpm check`，桌面壳预览用 `pnpm build:web` + `python -m se_manager.desktop`，
   打包由用户本人执行 `pnpm run package`。
2. 若还要继续加需求：先拆 `archive/application/commands.py`（299 行）与 `reconcile/application/queries.py`（277 行），
   再把新逻辑放进各自 feature 的 `application/`，不要往页面或 `api.py` 里堆。
3. 文案与常量的收口机制已经就位：字典层级用 `features/dictionary/types.ts` 的 `DICT_DEPTH_*`、资源类型根用
   `RESOURCE_TYPE_ROOT_ID`、对账适用范围用 `reconcile/scopeNote.ts`、复制范围用 `reconcile/collectPaths.ts` ——
   新增页面直接复用，别再写数字或各写一份文案。

## 活跃偏离

- D-01：唯一索引换名 `idx_resource_code_unique`
- D-02：M2 不等 M3 的校验层，直接复用 `resource/application/validation.py`（M3 已把它收口到 `checks.py`）
- D-04：不自动改号（原 A-01 方案作废），存量重复 = 拒绝启动
- D-06：R-037 移出范围，编号不可修改
- D-08：删作者连带删磁盘文件（M2-S4 已落地）
- D-09：导入覆盖「留空即清空」（M3-S4 已落地并写明文案）
- D-13：资源列表不做列头排序，R-012 缩为筛选 + 批量删除
