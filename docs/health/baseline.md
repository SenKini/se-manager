# 体量基线（2026-10-25，维护轮之后）

用 scripts/degradation_report.py 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 scripts/check_size.py（单文件 ≤300 行、单函数 ≤50 行，扫 apps/api/src 与 scripts）和 ESLint 的
max-lines / max-lines-per-function（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 191 | 10508 | 38 | 138 | 260（apps/web/tests/resource-form.spec.ts） | 48（apps/web/tests/archive-view.spec.ts 的 beforeEach） | 4.5% |
| scripts | 8 | 492 | 49 | 64 | 211（scripts/degradation_report.py，第三方脚本） | 28（main） | 0.0% |
| packaging | 2 | 103 | 4 | 99 | 99（packaging/nuitka/build.py） | 20（nuitka_command） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367 →
M5 156/7880 → M6 169/8943 → M7 187/10473 → 修复轮 188/10618 → 维护轮 191/10508。

维护轮的变化（commit 96f886b、1677f96、33bb9fb、17432f1）：

- 删除 7 个只出现一次的类型/助手与前端 1 个未用接口，净减约 60 行；
- 抽出 core/web.py（get_database）、core/values.py（optional_text / optional_int）、
  core/logfmt.py（display），替换 10 份 _database、19 份 _optional_*、6 份 _display；
  新增 3 个 core 模块共约 45 行，替换掉约 130 行重复实现；
- 新增 apps/web/src/components/PagerFooter.vue（分页栏 6 处样板 → 1 个组件），
  各列表页净减约 8 行，同时删掉 4 个只给分页栏用的 totalPages computed；
- 封面选择抽成 features/resource/components/ResourceCoverField.vue，
  ResourceFormView.vue 从 299 行代码回落到 270 行左右，解除 300 行上限的临界风险；
- 重复率 4.9% → 4.5%，最大文件仍是测试（resource-form.spec.ts 260 行），业务代码最大是
  apps/api/src/se_manager/features/impexp/application/preflight.py（256 行，仍接近上限，
  再加导入对象或校验规则前先按对象拆文件）。

重复块基线（.structure-baseline.json）已于本轮用维护后的代码重新生成，--compare 退出码 0。
默认 5 行窗口对 .vue 模板假阳性很多（相邻窗口互相匹配），看真实重复簇请加
--window 8 --min-occurrences 3。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 202 / SLOC 12457，单文件 p50=40、p90=139、max=1354。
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
