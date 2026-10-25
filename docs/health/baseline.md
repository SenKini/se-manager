# 体量基线（2026-10-25，M4 下载记录之后）

用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 138 | 6367 | 29 | 124 | 217（`apps/api/src/se_manager/features/download/application/commands.py`） | 41（同文件 `create_download`） | 4.3% |
| `scripts` | 8 | 466 | 42 | 63 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 103 | 4 | 99 | 99（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367。
M4 新增 `features/download/`（下载记录 CRUD、状态单向流转、批量推进整批拒绝）与前端三个页面 + 两个弹窗；
单文件 p90 119 → 124、max 182 → 217（下载用例的 commands 聚合了新增/编辑/删除/批量推进四组用例），
仍在 300/50 预算内，但 `commands.py` 已接近 300 行上限，M5 若继续往里加用例要先拆文件。

重复率 3.5% → 4.3%，增量来自下载列表页的统计卡/分页/加载样板与 `test_download_api.py` 的固定请求样板；
前端分页样板（`usePagedList` / `PagerFooter`）仍未抽，M5 开工前处理。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 149 / SLOC 8290，单文件 p50=31、p90=125、max=1354。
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
