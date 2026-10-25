# 体量基线（2026-10-25，M1、Element Plus、封面选择与 M2/M3 之后）

用 `scripts/degradation_report.py` 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 `scripts/check_size.py`（单文件 ≤300 行、单函数 ≤50 行，扫 `apps/api/src` 与 `scripts`）和 ESLint 的
`max-lines` / `max-lines-per-function`（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `apps` | 127 | 5325 | 25 | 119 | 182（`apps/api/src/se_manager/features/author/infrastructure/repository.py`） | 40（`apps/api/src/se_manager/features/config/application/commands.py` 的 `update_config`） | 3.5% |
| `scripts` | 8 | 466 | 42 | 63 | 211（`scripts/degradation_report.py`，第三方脚本） | 28（`main`） | 0.0% |
| `packaging` | 2 | 103 | 4 | 99 | 99（`packaging/nuitka/build.py`） | 20（`nuitka_command`） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325。
M3 新增 `features/author/`（作者 CRUD、类型关联、删除前预览与级联删除）与 `features/config/`
（目录配置、主目录唯一切换、路径检查与创建）、两个前端页面与 5 个测试文件；单文件 p90 91 → 119、
max 176 → 182，仍在 300/50 预算内。

重复率 2.7% → 3.5%，增量来自两处列表页的分页/加载 5 行样板与三份测试的固定挂载样板。
写测试时把超过 50 行的用例拆成「播种 helper + 断言用例」（`test_author_api.py` 的 `_seed_author_tree`），
避免测试函数成为新的最大函数。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 138 / SLOC 7248，单文件 p50=26、p90=119、max=1354。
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
