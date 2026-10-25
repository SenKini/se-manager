# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 plan.md。
> 最后更新：2026-10-25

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

- 里程碑：M7　切片：S7 汇合与文档　状态：已完成（2026-10-25）
- M7 落盘：
  - 后端 features/impexp：core/xlsx.py 通用写表；infrastructure/xlsx.py 读表；
    domain/models.py（Column、header_map、「扩展:字段名」）；
    application/{lookups,exporting,preflight,importing,errors}.py 与 api.py
    （GET template / GET export / POST preflight / POST import）。
  - 日志：GET /api/logs/export（时间/级别/内容三列），仍然只追加。
  - 前端 features/impexp（ImportView + 三个面板）与 components/ExportButton.vue，
    资源 / 下载 / 作者 / 日志四个列表页接入当前筛选导出。

## 已验证的事实

- pnpm check 全绿：ruff format/check、mypy、import-linter（4 契约）、check_size、
  pytest 108 passed、前端 typecheck / ESLint / Prettier / Vitest（11 文件 29 例）。
- M7 开发态往返验收（build/data-e2e、端口 8823）：2 条资源导出 5269 字节 xlsx，删 1 条后
  增量导入回到 2 条（新增 1、更新 1），覆盖导入更新 2 条并生成
  build/data-e2e/backups/import_resource_20261025_110111.db；日志导出 5288 字节 6 行。
- M1–M6 结论不变：下拉走 options?root_id=；扩展字段只挂 201–205/606；作者删除手动级联；
  同类型主目录唯一；下载状态单向 101→102；归档两条来源与二级级联删除已实测；
  对账 10020 文件 1.2s 且只读。
- 数据目录：开发态 build/data，打包后与 exe 同目录（ADR 0004）。

## 本轮修复（2026-10-25，M7 之后）

- 归档预检不再 500：主目录缺失时返回 `blocked_reason` 中文提示，读盘异常包成可读错误（`features/archive/application/queries.py`）；
- 二级资源类型不再显示裸 id（606）：新增 `apps/web/src/features/resource/typeOptions.ts`，二级列「上级类型 + 其下三级节点」，编辑存量 606 显示「动画 / 剧集」；
- 筛选栏日期范围控件不再拉伸整行：`.filters .el-date-editor { flex: none; }`（Element Plus 默认 flex-grow: 1）；
- `scripts/dev.mjs` 启动前探测 8765，被占用直接报错并提示杀进程，避免复用不挂新路由的旧 uvicorn；
- 用户报的「对账 405」「模板下载成 .htm」是旧进程造成的假故障，重启后 POST /api/reconcile/jobs 返回 400「主目录不存在: D:\\涩涩-数据」（其目录配置指向不存在的盘），模板下载返回 200 xlsx。
## 结构债

- structure_scan.py --compare .structure-baseline.json：无新增 >800 行文件（仍只有 docs/design/build.mjs）；
  基线仍是骨架期快照，M2 起新增的列表页/测试样板会被报「新增重复块」，未刷新基线以免掩盖债务。
- usePagedList / PagerFooter 仍未抽：各列表页继续复制分页样板。
- 页面体积：DownloadListView 已通过抽出 ExportButton 与共享样式压回 300 行内；
  ResourceFormView.vue 仍接近上限，新增字段前先拆块。
- impexp 的 exporting/preflight 各自做了字段到中文表头的映射，新增字段时两处要同步。

## 阻塞与风险

- R-021（二级改名同时改磁盘文件名）未实现：需求未定义入口，open-questions.md Q-2 仍为 ⚠。
- A-4（扫描是否递归）、Q-4（只扫主目录）仍为未确认假设，M6 已按默认实现。
- 对账任务结果只在内存，进程重启即丢失（需求未要求持久化）。
- 大文件导入上限 20000 行、预检与写入之间无二次校验，属已知边界。
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态。
- 新增后端路由后 uvicorn --reload 不会挂载，必须整树重启；旧 uvicorn 可能多份同时监听 8765。

## 下一步

1. 计划内 7 个里程碑全部完成；下一轮可做收尾：刷新 .structure-baseline.json 并抽 usePagedList/PagerFooter；
2. 处理 open-questions.md 中 Q-2（二级改名）与 A-4/Q-4 的确认，再决定是否补 R-021；
3. 发版时跑 pnpm run package（Nuitka onefile，路径需纯 ASCII），日常以开发态验收。
