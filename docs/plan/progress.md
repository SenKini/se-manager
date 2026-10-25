# 进度

> 每次会话结束重写本文件（≤120 行）。事实只写已发生的，计划写进 \`plan.md\`。
> 最后更新：2026-10-25

## 里程碑状态

| 里程碑 | 状态 | 已完成的切片 | 下一步 |
|---|---|---|---|
| M1 资源最小闭环 | 已完成 | S1 仓储与编号 / S2 列表 API / S3 列表页 / S4 表单 / S5 日志 / S6 汇合 / S7 界面 Element Plus 化 | — |
| M2 字典与扩展字段 | 已完成 | S1 字典树 / S2 写与删除校验 / S3 字典页 / S4 字段定义 CRUD / S5 字段页与资源扩展值 / S6 下拉统一与汇合 | — |
| M3 作者与目录配置 | 已完成 | S1 作者 CRUD / S2 删除级联 / S3 目录与主目录 / S4 路径校验与目录选择 / S5 作者页与目录页 / S6 汇合 | — |
| M4 下载记录 | 已完成 | S1 CRUD 与列表 / S2 状态流转与路径校验 / S3 批量推进整批拒绝 / S4 前端列表与表单 / S5 可归档池与汇合 | — |
| M5 归档 | 已完成 | S1 预检与扫描 / S2 清单与编号预览 / S3 文件操作 / S4 归档编排 / S5 前端三步流程 / S6 二级维护与级联删除 | — |
| M6 对账 | 已完成 | S1 扫描器与任务 / S2 五类差异 / S3 前端两页与导出 / S4 汇合验收 | 展开 M7 |
| M7 导入导出与日志中心 | 未开始 | — | 展开 \`tasks/M7.md\`（资源导入、日志导出、xlsx 通用） |

## 当前切片

- 里程碑：M6　切片：S4 汇合验收与文档　状态：已完成（2026-10-25）
- M6 落盘：
  - 后端新增 \`features/reconcile/\`：\`Scope\`（401/402 主目录、资源类型空 = 全部）、
    \`scanner.scan_tree\`（递归 + 取消 + 进度 + 不可读目录记录）、\`jobs\`（后台线程、最近 20 个任务、内存结果、
    \`running/done/cancelled/failed\`）、五类差异（file_missing / unregistered_file / duplicate_code /
    sequence_anomaly / orphan_extra）、\`kind=all\` 合成视图、xlsx 导出（openpyxl，中文表头四列）。
  - HTTP：\`POST /api/reconcile/jobs\`（202）、\`GET /jobs/{id}\`、\`POST /jobs/{id}/cancel\`、
    \`GET /jobs/{id}/differences?kind=&offset=&limit=\`、\`GET /jobs/{id}/export?kind=\`。
  - 前端新增 \`/reconcile\`（参数、轮询进度、分类计数、中断）与 \`/reconcile/result\`
    （六类切换带数量、明细表、上一类/下一类、复制路径、导出、重新检查）；侧栏「对账」启用。

## 已验证的事实

- \`pnpm check\` 全绿：ruff format/check、mypy 114 files、import-linter（4 契约）、\`check_size\`、
  pytest 99 passed、前端 typecheck / ESLint / Prettier / Vitest 25 例 / build。
- 对账开发态验收（10,020 个文件、临时数据目录）：\`status=done\`、\`scanned=10020\`、
  扫描 **1.2s**（需求 <60s）、\`file_missing=1\`、\`unregistered_file=9990\`、\`differences?kind=all\` total=9991；
  对账前后 \`resources\` 都是 31 条（只读）；导出 xlsx 123,890 字节、9992 行 × 4 列。
- 单测覆盖其余三类与只读快照：重复编号、流水号异常、孤儿扩展值；跑完 \`resource/resource_extra/
  resource_code_sequence/config\` 内容一致。
- M2–M5 结论不变：下拉走 \`options?root_id=\`；扩展字段只挂 201–205/606；作者删除手动级联；
  同类型主目录唯一；下载状态单向 101→102；归档两条来源与二级级联删除已实测。
- 桌面形态与数据目录不变：开发态数据库 \`build/data/se-manager.db\`，打包后与 exe 同目录（ADR 0004）。

## 结构债

- \`structure_scan.py --compare .structure-baseline.json\`：无新增 >800 行文件（仍只有 \`docs/design/build.mjs\`）；
  基线仍是骨架期快照，M2 起新增的列表页/测试样板会被报「新增重复块」，未刷新基线以免掩盖债务。
- \`usePagedList\` / \`PagerFooter\` 仍未抽：对账结果页与既有列表页继续复制分页样板；
  \`ReconcileRunView\` 已靠抽 \`ReconcileCounts\` 组件守住 300 行。
- \`ResourceFormView.vue\` 仍接近 300 行上限，M7 加导入入口前先拆表单块。

## 阻塞与风险

- R-021（二级改名同时改磁盘文件名）未实现：需求未定义入口，\`open-questions.md\` Q-2 仍为 ⚠。
- A-4（扫描是否递归）、Q-4（只扫主目录）仍为未确认假设，M6 已按默认实现（递归扫主目录）。
- 对账任务结果只在内存，进程重启即丢失（需求未要求持久化，属已知限制）。
- 本机沙箱下桌面窗口要求 ASCII 路径（.NET Framework 限制），验收统一用开发态。
- 新增后端路由后 \`uvicorn --reload\` 不会挂载，必须整树重启；旧 uvicorn 可能多份同时监听 8765。

## 下一步

1. 展开 \`docs/plan/tasks/M7.md\`（导入导出与日志中心）：先读 \`需求文档.md\` §4.8–§4.10 与设计 27，
   复用对账的 openpyxl 封装与前端导出模式；
2. M7 开工先抽 \`usePagedList\` / \`PagerFooter\`，再落资源导入与日志导出；
3. 保持 \`pnpm check\` 全绿与 Element Plus 主题映射作为提交前置。
