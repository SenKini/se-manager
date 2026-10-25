# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 plan.md。
> 最后更新：2026-10-25（打包轮：onefile 缓存解包、启动失败兜底）

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | — |
| M2 字典与扩展字段 | 已完成 | S1 字典树 / S2 写与删除校验 / S3 字典页 / S4 字段定义 CRUD / S5 字段页与资源扩展值 / S6 下拉统一与汇合 | — |
| M3 作者与目录配置 | 已完成 | S1 作者 CRUD / S2 删除级联 / S3 目录与主目录 / S4 路径校验与目录选择 / S5 作者页与目录页 / S6 汇合 | — |
| M4 下载记录 | 已完成 | S1 CRUD 与列表 / S2 状态流转与路径校验 / S3 批量推进整批拒绝 / S4 前端列表与表单 / S5 可归档池与汇合 | — |
| M5 归档 | 已完成 | S1 预检与扫描 / S2 清单与编号预览 / S3 文件操作 / S4 归档编排 / S5 前端三步流程 / S6 二级维护与级联删除 | — |
| M6 对账 | 已完成 | S1 扫描器与任务 / S2 五类差异 / S3 前端两页与导出 / S4 汇合验收 | — |
| M7 导入导出与日志中心 | 已完成 | S1 xlsx 基础设施 / S2 三类导出 / S3 模板与预检 / S4 写入与备份 / S5 导入页与导出按钮 / S6 日志导出 / S7 往返验收 | 计划内里程碑全部完成 |

## 当前切片

- 里程碑：M7 之后的迭代 13　状态：已完成（2026-10-25）
- 入口：`docs/plan/log/iteration-2026-10-25.md`；需求条目 R-058…R-070（迭代轮）、R-071…R-073（迭代 13）
  追加在 `docs/plan/requirements.md`。

## 迭代轮（2026-10-25）

- 删除资源同步删除文件：`features/resource/application/deletion.py`，只删数据目录（402 主目录）内的路径，
  目录用 `shutil.rmtree`；数据目录外/不存在/失败写进 `files_skipped` 的中文原因。导入覆盖模式删库时传
  `delete_files=False`，不搬动磁盘。
- 归档两种模式：`incremental`（追加）与 `replace`（先删除所选作者名下全部一级资源，再归档）；
  覆盖模式要求每条都有作者，接口 `POST /api/archive/execute` 带 `mode`。
- 归档=预填资源新增：条目弹窗补齐标题/类型/作者/修正情况/日期/封面（原生选文件）/备注/扩展字段，
  值随 `extras`、`cover_path`、`correction_id` 落库。
- 主动备份：`features/backup`（`POST /api/backups` 201、`GET /api/backups`），用 `VACUUM INTO` 生成
  `se-manager_YYYYMMDD_HHMMSS.db`，优先写「备份」主目录（404），否则数据库同目录 `backups/`；
  入口在目录配置页的「数据库备份」。
- 日志排版：`core/logfmt.py` 的 `block`（首行标题 + 分行明细）与 `change`（`标签：旧 → 新`），所有
  feature 的新增/编辑/删除日志统一；详情弹窗按行渲染，首行加粗。
- 下载状态只由操作推进：创建/编辑接口不接受 `download_status_id`（422），编辑已归档记录 400；
  表单状态改为只读文案。
- 资源列表支持作者与日期范围筛选（`author_id`、`date_from`、`date_to`），导出沿用当前筛选。
- 视觉与响应式：卡片等高（封面 140px、标题两行截断）、字典/字段/归档扫描统一 `.workspace` + `.panel`
  语言、去掉全部 `show-overflow-tooltip`、`body overflow: hidden` 且 1180/900px 两档断点不出现全局滚动条。

## 迭代 13（2026-10-25，第二轮）

- 高度适配：`.app` 固定 `height:100vh` + `grid-template-rows:minmax(0,1fr)`，`.main` 与分页栏
  不再被裁；`.el-dialog` 改为 flex 纵向 + `max-height:calc(100vh - 32px)`，内容区内部滚动，
  1280x620 / 1000x600 实测无全局滚动条，翻页栏与弹窗按钮始终可见。
- 三处独立批量填写弹窗：资源（类型/作者/修正/日期，`POST /api/resources/batch`）、作者
  （收藏状态/截至日期/作者类型，`POST /api/authors/batch`）、归档（类型/作者/修正/日期/备注，
  只改待提交清单）；留空字段不修改，空提交前端拦截，后端单条汇总日志。
- 对账按资源编号匹配（R-074）：目录名/文件名去扩展名优先，其次 `file_path`；只有该资源存在二级资源时
  才进入它的目录再扫一层（`ENTRY_DEPTH=1`），没有二级资源的目录不向下扫描；对账页面已去掉进度条。

## 维护轮 2：迁移整合与结构基线（2026-10-25）

- 迁移：`0003`/`0004` 并入 `0001_schema.sql` 与 `0002_seed.sql` 后删除；增量统一写
  `apps/api/migrations/incremental.sql`（每次启动重跑、必须幂等、不记版本），基础迁移只保留 0001/0002。
- 清理：删除陈旧 `apps/web/dist`、`build/tmp`、`build/*.log` 与各类缓存；import 图核查无孤儿源文件，
  模板目录仍被 `scripts/new_feature.py` 使用，保留。
- 去重：新增 `apps/web/tests/support/fixtures.ts`，六个测试文件的字典节点字面量改为复用；
  `.structure-baseline.json` 重新生成，`structure_scan.py --compare` 退出码 0。

## 修正轮（2026-10-25，用户反馈三项）

- 归档前二次确认：`features/archive/confirm.ts` 的 `confirmArchive(mode, rows)` 按增量/覆盖给不同文案，
  `ArchiveReviewView` 提交前 await，取消即返回；`mapping.ts` 承接 `toInput` 以守住 300 行。
- 编号前缀取 key 原样：`codes.py` 的 `prefix_for_type` 去掉 `.upper()`，606 的子资源编号回到 `episode_000001`；
  新增 `test_child_code_prefix_keeps_key_casing`。
- 字典操作列：列宽改为 40/104/104/120/72/52/192，「改标签 新增二级 删除」单行显示（截图 dict-ops2.png）。

## 日志格式轮（2026-10-25，用户反馈四项）

- 日志文案全面统一（用户要求「格式统一、不要奇形怪状」）：首行一律 `动作：对象`（`新增资源：COMIC_000001 标题`、
  `编辑资源：…`、`删除资源：…`、`批量填写资源：N 条`、`新增作者：…`、`编辑字典项：标签（key）`、
  `备份数据库：文件名`、`归档完成：目录扫描`…），明细行 `字段：值`，变更行 `字段：旧 → 新`；
  涉及字典/资源类型/字段/状态的值一律经 `core/logfmt.py` 的 `ref()` 写成「标签（key）」，
  空值经 `display()` 输出「无」，不再出现英文 key 直出、嵌套括号解释或 `（二级 N 条）` 这类附加语。
- 资源日志抽到 `features/resource/application/logs.py`（`created` / `updated` / `batch`），
  归档逐条写入改由 `create_resource(log_source=…)` 产生标准「新增资源」日志，
  归档批次只留一条汇总（模式/成功/失败/覆盖删除）；下载记录归档另写「下载记录已归档：URL」。
- 字典表列宽：selection 40 / key 118 / value 122 / 标签 96 / 属性 56 / 子项 48 / 操作 200，
  key、value 列 `mono-cell` 单行省略不折行；操作列 `ops-cell` 用 flex + nowrap 保证三按钮同排；
  树状展开箭头与 key 文字基线对齐（`.mono` 不再设 `display:block`，否则箭头会被挤到上一行）。
- 体积：归档写入抽成 `features/archive/application/writer.py`（`Prepared` + `archive_one`），
  下载字段展示抽成 `features/download/application/changes.py`，资源删除明细抽 `_detail_rows`。

## 打包轮（2026-10-25，用户反馈「exe 无法启动 / 想快速启动」）

- 快速启动：`packaging/nuitka/build.py` 改为 `--onefile-cache-mode=cached` +
  `--onefile-tempdir-spec={TEMP}/se-manager/{VERSION}`，版本号取自 `se_manager/version.py`
  （补成 4 段传给 `--file-version/--product-version`）。解包目录保留复用，命中时只做 CRC 校验；
  实测冷启动 1.3 s、热启动 0.2 s 就绪，缓存内 `python3.dll` 的 mtime 未被重写（未重复解压）。
- 启动兜底：`desktop.main()` 把 `Settings()` 与 `configure_logging()` 也纳入异常处理
  （exe 放在只读目录时退回内存日志并回写 WARNING），并在启动时记录
  `executable / frozen / data_dir`，避免无控制台时静默退出。
- 产物：`build/nuitka/se-manager.exe` 33,625,600 字节（32.1 MB）；`--serve` 冒烟 health 200。
- 数据目录修正（用户反馈「移动 exe 后读不到同目录 db」）：onefile 子进程里的 `sys.executable` 指向
  `%TEMP%` 解包缓存，`executable_dir()` 原先直接用它，导致 db 与日志写进缓存目录。改为优先从
  `NUITKA_ONEFILE_PARENT` 取父进程路径（`QueryFullProcessImageNameW`），取不到才退回 `sys.executable`；
  `test_paths.py` 补 3 例（父进程优先、无环境变量、非法 pid）。

## 已验证的事实

- pnpm check 全绿：ruff format/check、mypy、import-linter（4 契约）、check_size、
  pytest 128 passed、前端 typecheck / ESLint / Prettier / Vitest（13 文件 35 例）。
- 开发态 e2e（临时数据目录 8831）：`POST /api/resources/batch` 两条资源同时改类型/作者/日期，
  列表回读 type_label=动画、author_name=批量作者、date=2026-02-01，日志首行「批量填写资源」；
  `POST /api/authors/batch` 两位作者收藏状态改为 602。
- CDP 实测弹窗：1280x620 下资源批量弹窗 520x311（top 16、bottom 327），归档条目弹窗 496 高、
  内容区 423 高滚动 685，均未触发全局滚动。
- 开发态接口实测：POST /api/backups 201 生成约 1.0 MB 备份；资源删除返回 `files_deleted` 与
  `files_skipped`；归档覆盖模式 `replaced` 计数正确；下载记录带状态创建返回 422。
- 对账按编号匹配实测（临时数据目录 8833）：`COMIC_000001/` 只有一级资源时扫描 1 个条目、未登记为空；
  加二级 `EPISODE_000001` 指向 `ch1.cbz` 后扫描 3 个条目，只有 `cover.jpg` 报未登记。
- 截图见 build/artifacts/iter2/（资源列表/卡片、字典、字段、归档入口与扫描、确认清单、条目弹窗、
  日志详情、目录配置与备份弹窗、新增下载）。
- M1–M7 结论不变：下拉走 options?root_id=；扩展字段只挂 201–205/606；作者删除手动级联；
  同类型主目录唯一；下载状态单向 101→102；归档两条来源与二级级联删除已实测；对账只读。
- 数据目录：开发态 build/data，打包后与 exe 同目录（ADR 0004）。
- 版本 2.0.0：`pnpm run build:web` + `packaging/nuitka/build.py --skip-web` 产出 `build/nuitka/se-manager.exe`
  （33,548,800 字节），`--serve` 冒烟返回 `{"status":"ok","version":"2.0.0"}`，数据库与日志落在
  `SE_MANAGER_DATA_DIR` 下、迁移全量应用；窗口形态受本机非 ASCII 路径限制未复测。

## 结构债

- 各列表页仍各自维护 page / total / load() 三个状态（分页栏已收敛，取数逻辑未抽 composable）。
- impexp 的 exporting/preflight 各自做了字段到中文表头的映射，新增字段时两处要同步。
- 归档条目弹窗与资源表单的字段集合已经接近，但仍是两套表单（资源表单多了文件路径等）。
- structure_scan.py 默认 5 行窗口对 .vue 假阳性多，看重复簇用 --window 8 --min-occurrences 3。

## 阻塞与风险

- R-021（二级改名同时改磁盘文件名）未实现：需求未定义入口，open-questions.md Q-2 仍为 ⚠。
- A-4/Q-4（扫描深度）已由 R-073/R-074 明确为「按编号匹配 + 有二级资源才进一层」，假设关闭。
- 对账任务结果只在内存，进程重启即丢失（需求未要求持久化）。
- 大文件导入上限 20000 行、预检与写入之间无二次校验，属已知边界。
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态。
- 新增后端路由后 uvicorn --reload 不会挂载，必须整树重启；旧 uvicorn 可能多份同时监听 8765。

## 下一步

1. 处理 open-questions.md 中 Q-2（二级改名）的确认，再决定是否补 R-021；
2. 若取数样板继续增长，抽 composables/usePagedList；
3. 发版时跑 pnpm run package（Nuitka onefile，路径需纯 ASCII），日常以开发态验收。
