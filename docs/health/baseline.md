# 体量基线（2026-10-25，M6 对账之后）

用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 169 | 8943 | 36 | 139 | 252（`apps/api/src/se_manager/features/archive/application/commands.py`） | 48（`apps/web/tests/archive-view.spec.ts` 的 `beforeEach`） | 4.4% |
| `scripts` | 8 | 466 | 42 | 63 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 103 | 4 | 99 | 99（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367 →
M5 156/7880 → M6 169/8943。M6 新增 `features/reconcile/`（只读扫描器、五类差异、内存任务注册表、xlsx 导出）
与前端对账运行页/结果页；单文件 p50 35 → 36、p90 136 → 139、max 仍 252：
`archive/application/commands.py` 聚合了下载归档/扫描归档/预检/编号预览四组用例，已接近 300 行上限，
**下一个归档相关需求（如 R-021 改名）必须先按来源拆文件，不能继续往里塞**。
对账模块按职责拆成 domain/infrastructure(scanner,repository,xlsx)/application(jobs,queries)/api 五个文件，
最大文件远低于上限，可作为后续模块的参考切法。

重复率 5.0% → 4.4%，M6 没有复制列表页样板（对账两页是一次性流程页）。
`usePagedList` / `PagerFooter` 仍未抽，M7 开工时先处理，避免导入导出与日志页继续复制。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 180 / SLOC 10866，单文件 p50=38、p90=139、max=1354。
- 超阈值项只有 `docs/design/build.mjs`（1354 行，函数 52、51 行）——这是原型设计稿附带的生成脚本，
  属于既有设计资产，不纳入工程代码预算；新增业务代码仍受上表与硬门禁约束。

## 复现

```bash
python scripts/degradation_report.py apps
python scripts/degradation_report.py scripts
python scripts/degradation_report.py packaging
python scripts/degradation_report.py .          # 全仓，含 docs/design/
```

对比下一版时看的是斜率：单文件 p90、最大函数行数、重复率三项任一明显上升，就拆模块而不是调阈值。
