# 进度

> 只记录已发生的事实（≤120 行），计划见 plan.md。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 说明 |
|---|---|---|
| M1 资源最小闭环 | 已完成 | 列表/新增/编辑/删除、卡片视图、Element Plus 界面 |
| M2 字典与扩展字段 | 已完成 | 字典树、字段定义、资源扩展值 |
| M3 作者与目录配置 | 已完成 | 作者类型与收藏状态、四类目录、主目录约束 |
| M4 下载记录 | 已完成 | 状态单向流转、批量推进、删除 |
| M5 归档 | 已完成 | 下载记录/目录扫描两种来源、增量与覆盖 |
| M6 对账 | 已完成 | 五类差异扫描、可中断、导出 xlsx |
| M7 导入导出与日志 | 已完成 | xlsx 模板/导入/导出、日志中心 |

计划内里程碑全部完成，之后都是迭代轮，需求条目见 `requirements.md`，逐轮记录见 `log/`。

## 最近一轮（2026-10-25，m09762 + m09794 + m09550）

- 修复含二级资源的确认清单勾选级联：`ArchiveReviewTable` 的 `el-table` 加
  `:tree-props="{ children: '__no_children__' }"`，避免子条目被当成树节点随父行勾选，
  重新出现「勾一个一级却提交两条」的同源路径报错；补回归测试。
- 归档子条目的别名与扩展字段：确认后端 writer 与前端 `ArchiveChildEditor → ChildItemDialog` 链路已透传
  `alias/extras`，补前后端测试；资源表单与二级编辑的别名在开发态实测可保存（PATCH 200 后回读一致）。
- 排查结论：用户实际运行的是 21:02 打包的旧 `se-manager.exe`，该包早于本轮改动，因此出现旧界面与旧行为；
  开发态 :8765/:5173 已验证正常，决定重新打包一次覆盖旧包。
- 维护：`blankToNull` 抽到 `apps/web/src/lib/text.ts`（download/author/resource 共用）；
  归档选项加载抽成 `useArchiveOptions`，`ArchiveReviewView` 只保留编排。
- 门禁：pytest 147 passed；前端 13 文件 39 例，typecheck/ESLint/Prettier 全绿。

## 前一轮（2026-10-25，m09127 + m09431）

- 二级资源改为独立页面 `/resources/:id/children`：按父资源加载，支持搜索、类型筛选、批量填写、
  打开/编辑/删除；删除跨父级接口 `GET /api/resources/children` 与对应组件。
- 归档条目对话框只勾选二级（名称/形态/大小）；标题、类型、作者、日期、封面、扩展字段在确认清单
  展开行里逐条编辑（`ArchiveChildEditor` 复用 `ChildItemDialog`），保存后回写并重算编号。
- 确认清单表格抽成 `ArchiveReviewTable`，筛选栏内联增量/覆盖切换，`usePreviewCodes` 负责预览编号。
- m09431 修正：二级条目大小按 B/KB/MB/GB 显示（`formatSize`），去掉提示文案里的举例。

## 已交付要点

- 资源：编号按类型自动分配（`ANIME_000001`）；新增时可填绝对文件路径，按 402 主目录搬入并按编号
  命名（一级 `{code}{ext}`、二级保留原名，失败回滚）；`POST /api/resources/{id}/open` 打开文件或目录。
- 删除资源同步删除 402 主目录内的文件（目录 rmtree），越界或失败记入 `files_skipped`；导入覆盖不删文件。
- 字典：六类（下载状态/资源类型/文件类型/目录类型/修正情况），下拉一律走 `options?root_id=`；
  被引用或仍有子项的字典项不可删。
- 字段：只挂在资源类型 201–205 与二级类型 606 上，key 同类型内唯一，资源扩展值存 `resource_extra`。
- 作者：类型仅 201–205、收藏状态 601–603；删作者手动级联（扩展值→二级→一级）。
- 目录：归档 401 / 资源 402 / 日志 403 / 备份 404，同类型主目录唯一且不可删。
- 下载记录：状态 101→102→103 单向推进，编辑接口不接受状态；批量推进逐条返回 rejected；
  `POST /api/downloads/archive` 把 102 标成 103；删记录不删磁盘文件。
- 归档：`preflight|scan|preview-codes|execute|subdirs`，来源 download/scan，`mode=incremental|replace`
  （replace 先删该作者全部一级资源）；归档即预填的资源新增；二级编号按自身类型分配，
  默认取上级类型下第一个二级类型。扫描范围用懒加载目录树（`GET /api/archive/subdirs?path=` 逐层取直接子目录），
  任意层级子目录都可扫描。
- 对账：文件缺失、未登记文件、重复编号、流水号异常、孤儿扩展值五类，只读、可中断、导出 xlsx。
- 导入导出：模板/导出/预检/导入（xlsx base64，按表头名识别列，扩展列 `扩展:字段名`）；
  覆盖模式先 `VACUUM INTO` 备份到 404 目录。
- 备份：`POST /api/backups` 用 VACUUM INTO，优先写 404 主目录，未配置写库同目录 `backups/`。
- 日志：只入库不落文件；统一由 `core/logfmt.py` 的 `entry/field/changed/ref/display` 组装，
  首行「动作：对象」，编辑给「执行前/执行后」两段，空值显示「无」。导出走 `GET /api/logs/export`。
- 前端：Element Plus 全量引入，`--el-*` 映射设计 token（`styles/element-theme.css`）；
  `.app` 固定视口高度、表格操作列 `fixed="right"`、去掉溢出 tooltip、弹窗内部滚动。

## 工程事实

- 门禁 `pnpm check`：ruff format/check、mypy strict、import-linter（4 契约：api→features→core）、
  check_size（文件 ≤300 行 / 函数 ≤50 行）、pytest、前端 typecheck/ESLint/Prettier/Vitest。
- 本机跑门禁前需 `export TMP/TEMP=$PWD/build/tmp PYTHONPATH=$PWD/.pysite`，且 `build/tmp` 必须存在。
- 新增后端路由后 uvicorn --reload 不会挂载，必须整树重启（taskkill /T），并确认没有多份进程占 8765。
- 打包：Nuitka `--onefile`，`build.py` 强制 `TMP/TEMP=build/tmp/nuitka` 规避 LNK1104；
  数据目录跟 `NUITKA_ONEFILE_PARENT` 的父进程（即被双击的 exe）走；GUI 只能从纯 ASCII 路径加载，
  非 ASCII 路径下 .NET 加载 WebView 运行时失败，本机验收一律用开发态。
- 数据目录：开发态 `build/data`，打包后与 exe 同目录（ADR 0004）。

## 结构债

- 列表页各自维护 page/total/load，取数逻辑未抽 composable（分页栏已收敛）。
- impexp 的 exporting/preflight 各做一份字段到中文表头映射，新增字段要两处同步。
- 归档条目弹窗与资源表单字段集合接近，仍是两套表单。
- `structure_scan.py` 默认 5 行窗口对 .vue 假阳性多，看重复簇用 `--window 8 --min-occurrences 3`。

## 未实现与风险

- R-021（二级改名同时改磁盘文件名）未实现，open-questions Q-2 仍为 ⚠。
- 对账结果只在内存，进程重启即丢失（需求未要求持久化）。
- 导入上限 20000 行，预检与写入之间无二次校验。