# 体量基线

`scripts/degradation_report.py` 的快照，用来看趋势，不是门禁。硬门禁是 `scripts/check_size.py`
（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和前端 ESLint 的
`max-lines` / `max-lines-per-function`。

## 工程代码（2026-10-25，不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | p50 | p90 | max | 最长函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 220 | 13104 | 41 | 159 | 307（api/tests/test_archive_execute.py） | 52（web/tests/resource-children.spec.ts `describe`） | 5.5% |
| scripts | 8 | 492 | 49 | 64 | 211（degradation_report.py，第三方脚本） | 28（`main`） | 0.0% |
| packaging | 3 | 258 | 127 | 127 | 127（icons/make_icons.py） | 29（`render`） | 0.0% |

三个超阈值项都在测试或第三方脚本里：`test_archive_execute.py` 307 行、`resource-children.spec.ts`
的 `describe` 52 行、apps 重复率 5.5%。业务代码最大文件 256 行、最大函数
`archive/application/commands.py` 的 `_archive_download` 不足 50 行，仍在预算内。

## 全仓（含设计稿工具）

232 文件 / 15208 SLOC，p50=42、p90=160、max=1354。超阈值的是
`docs/design/build.mjs`（1354 行，设计稿附带的生成脚本，不纳入工程预算）。

## 复现

```bash
python scripts/degradation_report.py apps
python scripts/degradation_report.py scripts
python scripts/degradation_report.py packaging
python scripts/degradation_report.py .          # 含 docs/design/
```

对比下一版看斜率：单文件 p90、最大函数行数、重复率任一明显上升就拆模块，不要调阈值。
重复率用 6 行窗口；`structure_scan.py` 默认 5 行窗口对 .vue 假阳性多，看重复簇用
`--window 8 --min-occurrences 3`。
