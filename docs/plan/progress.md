# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 plan.md。
> 最后更新：2026-10-25（二级资源改为独立页面；归档条目只勾选；确认清单与资源界面统一）

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1–S7（含界面 Element Plus 化） | — |
| M2 字典与扩展字段 | 已完成 | S1–S6 | — |
| M3 作者与目录配置 | 已完成 | S1–S6 | — |
| M4 下载记录 | 已完成 | S1–S5 | — |
| M5 归档 | 已完成 | S1–S6 | — |
| M6 对账 | 已完成 | S1–S4 | — |
| M7 导入导出与日志中心 | 已完成 | S1–S7 | 计划内里程碑全部完成 |

## 当前切片

- 里程碑：M7 之后的迭代轮　状态：六项迭代已完成（2026-10-25，版本 2.1.0）
- 需求条目 R-058…R-075 追加在 `docs/plan/requirements.md`，日志见
  `docs/plan/log/iteration-2026-10-25.md`。

## 二级资源独立页面 + 归档界面统一（2026-10-25，m09127）

- 二级资源：弹窗改为独立页面 `/resources/:id/children`（`ResourceChildrenView`），按父资源加载、
  搜索/类型筛选、批量填写、打开/编辑/删除；删除跨父级接口 `GET /api/resources/children` 与
  `features/resource/infrastructure/children.py`、`listChildResources`；资源行「二级」按钮改为路由跳转。
- 归档条目：「编辑归档条目」对话框里的二级改为**仅勾选**（`ArchiveChildTable` 只保留名称/形态/大小），
  不再内联编辑标题/类型/作者。
- 确认清单：表格抽成 `ArchiveReviewTable`，筛选栏内联增量/覆盖切换；展开行显示二级并可直接「编辑」
  （`ArchiveChildEditor` 复用 `ChildItemDialog`，保存后回写清单并重算编号）；`usePreviewCodes` 负责预览编号。
- 归档六项 bug 修复（2026-10-25，m08690，历史）

- 编号：二级资源按自身类型分配编号（归档默认取上级类型的第一个二级类型，如 203 → 606 episode），
  `_create_child` 走 `type_choices.child_type_id`；`POST /api/archive/preview-codes` 支持
  `items: [{type_id, children: [type_id|null]}]`，一次预览一级与二级的连续编号。
- 二级列表：新增专属展示与批量填写能力（类型继承上级，只改作者/修正/日期）、打开/编辑/删除；
  该能力在 m09127 改为独立页面 `/resources/:id/children`，跨父级列表接口已删除。
- 归档条目：`ArchiveItemDialog` 的二级只保留勾选（m09127 起标题/类型/作者移到确认清单），
  `ArchiveChildTable` 用 `syncing` + `toggleRowSelection` 回填勾选，勾选随条目保存。
- 归档确认清单：`type="expand"` 展开显示每个二级的预览编号/类型/作者/日期（作者默认继承上级），
  `ArchiveChildPreview` 只读展示。
- 批量填写：`ResourceBatchDialog` 增加 `showType`（默认 true，二级页传 false）。

## 六项迭代（2026-10-25，版本 2.1.0，未打包）

- 日志只入库：删除 `core/logging.py` 的 FileHandler 与 `desktop.default_log_file`，数据目录不再产生
  `logs/`；导出仍走 `GET /api/logs/export`。
- 新增资源搬文件：`features/resource/application/placement.py` 在 402 主目录存在且源不在主目录内时，
  把绝对路径文件搬到目标目录并按编号命名（一级 `{code}{ext}`、二级保留原名），失败调用 `restore` 回滚；
  `file_path` 仍非必填（m07884 澄清），编辑不搬。
- 资源「打开」：`POST /api/resources/{id}/open`（`os.startfile`，缺路径/文件不存在/无关联均返回中文 400），
  列表与二级弹窗都有入口。
- 下载手动归档：`POST /api/downloads/archive` 只把 102 标成 103，其余进 `rejected`；
  列表新增「标记已归档」与「删除」。
- 归档二级编辑统一：新 `ChildItemDialog.vue` 同时被资源二级弹窗与归档条目弹窗复用，
  只保留一套二级字段（标题/日期/封面/备注/扩展字段），归档弹窗不再内联输入标题。
- 日志日期筛选：日志列表改用与资源一致的单个 `daterange` 控件（m08041）。
- 版本号：`se_manager/version.py`、两个 `pyproject/package.json` 统一到 2.1.0。

## 本轮（2026-10-25，二级资源可选三级类型，m08179）

- 后端：`resource/application/commands.py` 的 `_resolve_parent` 增加 `type_id` 参数并在其中调用
  `_ensure_child_type`——二级资源的类型只能是上级类型，或上级类型下一层的三级类型（203 动画 ↔ 606 剧集）；
  `PATCH /api/resources/{id}` 改 type_id 时用 `_ensure_child_type_of` 按当前父级校验，越级返回 400
  「二级资源的类型必须是上级类型或其下的二级类型」。
- 前端：`ChildItemDialog.vue` 增加「类型」下拉（`buildTypeOptions({child:true, parentTypeId, ...})` 复用
  资源表单的选项构造，默认选中上级类型；切换类型会清空扩展值），资源二级弹窗表格加「类型」列，
  归档条目弹窗的二级编辑同样可选类型（归档后端本就透传 `child.type_id`）。
- 验证：`test_resource_api.py::test_child_can_pick_third_level_type`（606 → 201 越级 400 → 回 203）；
  前端 `resource-children.spec.ts` 覆盖「动画 / 剧集」选项与提交 `type_id:606`；
  dev 实测二级弹窗显示「动画 / 剧集」并截图 `build/artifacts/child-type-select.png`。
- 门禁：`pnpm check` 全绿（pytest 140、前端 13 文件 36 例）。

## 本轮（2026-10-25，m08376 四项）

- 日志统一为 `entry()`：首行「动作：对象」，需要时给出「执行前：」「执行后：」两段，段内每行「字段: 值」；
  新增/批量/状态类只给执行后，编辑给两段，删除只给执行前；全部 feature 的日志 builder 都改用它，
  旧 `block/note/change` 已删除；前端详情弹窗按段渲染（`LogListView.vue` 的 `detailView`）。
- 二级资源类型只列上级类型下的二级类型（上级没有二级类型才沿用上级类型），`buildTypeOptions` 与
  `ChildItemDialog` 的默认选中同步；后端校验不变（仍允许上级类型以兼容旧数据）。
- 10 个 el-table 的「操作」列加 `fixed="right"`（资源/下载/作者/目录/字典/字段/日志/对账/归档/二级弹窗）。
- 目录资源打开：`opening.open_resource` 对目录改用 `os.startfile(path, "explore")`，修复 WinError 5。
- 测试：新增 `test_log_structure.py`（4 例：新增只有执行后、编辑两段、promote 状态前后、删作者只有执行前）、
  `test_resource_placement.py::test_open_directory_uses_explore_verb`；下载状态流转拆到
  `download/application/transitions.py`（原 commands.py 301 行超限），pytest 145 passed。
- 截图：`build/artifacts/log-sections.png`（执行前/执行后分段）、`resources-fixed-ops.png`。

## 前几轮结论（保留摘要）

- 删除资源同步删文件（只删 402 主目录内，目录 rmtree，越界/失败进 `files_skipped`）；导入覆盖传
  `delete_files=False`。
- 归档两模式：`incremental` / `replace`（先删所选作者名下全部一级资源，每条必须有作者）；归档=预填资源新增。
- 主动备份 `POST /api/backups`（VACUUM INTO，优先 404 主目录，否则库同目录 `backups/`）。
- 日志文案：统一由 `core/logfmt.py` 的 `entry/field/changed/ref/display` 组装（旧格式已被本轮取代）；
  label 带 key 用 `ref()` → `标签（key）`，空值 `display()` → `无`；归档逐条写标准「新增资源」，批次只留汇总。
- 字典列宽 40/118/122/96/56/48/200，key/value 单行省略；操作列 flex+nowrap；树箭头不再被 `.mono` 的
  `display:block` 挤到上一行。
- 视觉/响应式：卡片等高（封面 140px、标题两行截断）、字典/字段/归档扫描统一 `.workspace`+`.panel`、
  去掉全部 `show-overflow-tooltip`、`.app` 固定视口高度、弹窗内部滚动，1280x820/620、1000x600 无全局滚动条。

## 打包轮（保留结论）

- `--onefile-cache-mode=cached` + `--onefile-tempdir-spec={TEMP}/se-manager/{VERSION}`，冷启动 1.3 s、
  热启动 0.2 s；`build.py` 强制 `TMP/TEMP=build/tmp/nuitka` 规避 LNK1104。
- 数据目录取 `NUITKA_ONEFILE_PARENT` 的父进程目录（`QueryFullProcessImageNameW`），移动 exe 时 db 跟着走；
  `test_paths.py` 覆盖父进程优先/无变量/非法 pid。
- 本机沙箱下 exe 只能解包到工作区（非 ASCII 路径 → .NET 加载失败），GUI 验收一律用开发态。

## 已验证的事实

- pnpm check 全绿：ruff format/check、mypy（147 files）、import-linter（4 契约）、check_size、
  pytest 148 passed、前端 typecheck / ESLint / Prettier / Vitest（13 文件 36 例）。
- 开发态 e2e（隔离目录 build/data-e2e，端口 8831）：启动后只有 `se-manager.db`、无 `logs/`；
  建 402 主目录后新增资源把 `src_a/movie2.cbz` 搬到 `media/COMIC_000002.cbz`；
  `/open` 对 .txt 返回 200、对无关联扩展名 400；下载 PATCH→promote→archive→delete 全链路通，
  日志依次出现「标记已归档 / 标记待归档 / 编辑下载记录 / 新增下载记录」。
- 截图：build/artifacts/iter-resources.png（打开/编辑/二级/删除）、iter-downloads2.png（查看/编辑/删除）、
  iter-logs.png（日期范围）、iter-new-resource.png（文件路径 + 选择文件 + 提示）。
- M1–M7 结论不变：下拉走 options?root_id=；扩展字段只挂 201–205/606；作者删除手动级联；同类型主目录唯一；
  下载状态单向 101→102；归档两条来源与二级级联删除；对账只读。
- 数据目录：开发态 build/data，打包后与 exe 同目录（ADR 0004）。

## 结构债

- 各列表页仍各自维护 page / total / load() 三个状态（分页栏已收敛，取数逻辑未抽 composable）。
- impexp 的 exporting/preflight 各自做了字段到中文表头的映射，新增字段时两处要同步。
- 归档条目弹窗与资源表单字段集合接近，但仍是两套表单（资源表单多了文件路径）。
- structure_scan.py 默认 5 行窗口对 .vue 假阳性多，看重复簇用 --window 8 --min-occurrences 3。

## 阻塞与风险

- R-021（二级改名同时改磁盘文件名）未实现：需求未定义入口，open-questions.md Q-2 仍为 ⚠。
- 对账任务结果只在内存，进程重启即丢失（需求未要求持久化）。
- 大文件导入上限 20000 行、预检与写入之间无二次校验，属已知边界。
- 新增后端路由后 uvicorn --reload 不会挂载，必须整树重启；旧 uvicorn 可能多份同时监听 8765。