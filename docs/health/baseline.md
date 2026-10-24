# 体量基线（2026-10-24）

首版骨架落盘时用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 34 | 434 | 8 | 31 | 48（`apps/web/src/api/client.ts`） | 25（`api/src/se_manager/app.py` `create_app`） | 0.0% |
| `scripts` | 8 | 459 | 42 | 61 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 70 | 4 | 66 | 66（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

## 全仓（含 docs/design/ 设计稿工具）

- 文件 45 / SLOC 2317，单文件 p50=12、p90=49、max=1354。
- 超阈值项只有 `docs/design/build.mjs`（1354 行，函数 52、51 行）——这是原型设计稿附带的生成脚本，
  属于既有设计资产，不纳入工程代码预算；新增业务代码仍受上表与硬门禁约束。

## 复现

```bash
python scripts/degradation_report.py apps
python scripts/degradation_report.py scripts
python scripts/degradation_report.py .          # 全仓，含 docs/design/
```

对比下一版时看的是斜率：单文件 p90、最大函数行数、重复率三项任一明显上升，就拆模块而不是调阈值。
