# 体量基线（2026-10-25，M7 导入导出与日志中心之后）

用 scripts/degradation_report.py 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 scripts/check_size.py（单文件 ≤300 行、单函数 ≤50 行，扫 apps/api/src 与 scripts）和 ESLint 的
max-lines / max-lines-per-function（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 187 | 10473 | 40 | 139 | 256（apps/api/src/se_manager/features/impexp/application/preflight.py） | 48（apps/web/tests/archive-view.spec.ts 的 beforeEach） | 5.0% |
| scripts | 8 | 466 | 42 | 63 | 211（scripts/degradation_report.py，第三方脚本） | 28（main） | 0.0% |
| packaging | 2 | 103 | 4 | 99 | 99（packaging/nuitka/build.py） | 20（nuitka_command） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367 →
M5 156/7880 → M6 169/8943 → M7 187/10473。M7 新增 features/impexp（xlsx 读写、引用索引、三类导出、
预检、写入与备份）、core/xlsx.py、日志导出，以及前端导入页与导出按钮：
单文件 p50 36 → 40、p90 139 → 139、max 252 → 256（impexp/application/preflight.py 集中了三类对象的
逐行校验，仍在上限内但已接近，**再加导入对象或校验规则前先按对象拆文件**）。
重复率 4.4% → 5.0%：导出的三类对象各自拼表头，exporting 与 preflight 各有一份字段到中文表头映射，
新增字段要两处同步，后续可合并成一份 Column 定义。

usePagedList / PagerFooter 仍未抽；M7 只把 .batchbar/.notice/.hint 等重复样式收敛到
apps/web/src/styles/layout.css，并把导出按钮抽成 components/ExportButton.vue，页面体积暂时守住 300 行。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 198 / SLOC 12396，单文件 p50=40、p90=141、max=1354。
- 超阈值项只有 docs/design/build.mjs（1354 行，函数 52、51 行）——这是原型设计稿附带的生成脚本，
  属于既有设计资产，不纳入工程代码预算；新增业务代码仍受上表与硬门禁约束。

## 复现

```bash
python scripts/degradation_report.py apps
python scripts/degradation_report.py scripts
python scripts/degradation_report.py packaging
python scripts/degradation_report.py .          # 全仓，含 docs/design/
```

对比下一版时看的是斜率：单文件 p90、最大函数行数、重复率三项任一明显上升，就拆模块而不是调阈值。
