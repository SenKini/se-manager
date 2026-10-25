# 体量基线（2026-10-25，M1、Element Plus、封面选择文件与 M2 之后）

用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 98 | 3505 | 20 | 91 | 176（`apps/api/src/se_manager/features/resource/application/commands.py`） | 38（`apps/api/src/se_manager/core/filedialog.py` 的 `_show_dialog`） | 2.7% |
| `scripts` | 8 | 466 | 42 | 63 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 103 | 4 | 99 | 99（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

M1 新增（相对骨架基线）：`apps` 37 → 66 文件、655 → 1779 SLOC，全部在 300/50 预算内；
重复率从 0.0% 升到 1.6%，集中在分页查询与列表页的 5 行模板（见 `docs/plan/log/M1.md` 的结构门禁段）。
Element Plus 改造（S7）把页面内的控件样板换成组件库调用，SLOC 只增加 5 行（`styles/layout.css` 反而从 368 行压到约 190 行，
腾出的行数被 `element-theme.css` 的主题映射吸收），重复率维持 1.6%。

封面「选择文件」新增 3 个文件（`core/filedialog.py`、`api/files.py`、`tests/test_files_api.py`）+ 1 个前端用例，
`apps` 66 → 69 文件、1779 → 1999 SLOC；重复率升到 2.0%，增量是测试里重复的挂载样板，暂不抽公共 fixture。

M2（字典与扩展字段）：`apps` 69 → 98 文件、1999 → 3505 SLOC，新增 `features/dictionary/` 与 `features/field/`
两个四层 feature、5 个前端页面/组件、7 个测试文件；单文件 p90 55 → 91、max 199 → 176（`resource/application/commands.py`，
扩展值校验与差异日志都在这里，仍在 300 行内）。重复率 2.0% → 2.7%，增量主要是三个列表页的 `load(false)` / 分页脚
5 行样板与三份测试的固定列样板；后者属测试夹具，前者记入 M3 待办（抽 `usePagedList` 与 `PagerFooter`）。
后端重复块已消除一处：`field/application/commands.py` 的 `_ancestors` 删除，改调 `repository.ancestor_chain`。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 109 / SLOC 5428，单文件 p50=23、p90=103、max=1354。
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
