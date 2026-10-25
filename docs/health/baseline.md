# 体量基线（2026-10-25，M5 归档与二级资源之后）

用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 156 | 7880 | 35 | 136 | 252（`apps/api/src/se_manager/features/archive/application/commands.py`） | 48（`apps/web/tests/archive-view.spec.ts` 的 `beforeEach`） | 5.0% |
| `scripts` | 8 | 466 | 42 | 63 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 103 | 4 | 99 | 99（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367 → M5 156/7880。
M5 新增 `features/archive/`（预检、扫描、编号预览、两种来源的归档编排）与前端归档三步流程，
外加二级资源维护（级联删除接口、二级弹窗、表单父级）。单文件 p50 29 → 35、p90 124 → 136、max 217 → 252：
`archive/application/commands.py` 聚合了下载归档/扫描归档/预检/编号预览四组用例，已接近 300 行上限，
**下一个归档相关需求（如 R-021 改名）必须先按来源拆文件，不能继续往里塞**。

重复率 4.3% → 5.0%，增量主要是前端归档三页的加载/分页样板与归档测试的播种样板；
`usePagedList` / `PagerFooter` 仍未抽，作为 M6 的开工项。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 167 / SLOC 9803，单文件 p50=35、p90=136、max=1354。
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
