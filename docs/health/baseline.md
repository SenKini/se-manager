# 体量基线（2026-10-25，归档六项 bug 修复之后）

用 scripts/degradation_report.py 生成的快照，用于看趋势，不作为硬门禁。
硬门禁是 scripts/check_size.py（单文件 ≤300 行、单函数 ≤50 行，扫 apps/api/src 与 scripts）和 ESLint 的
max-lines / max-lines-per-function（前端）。

## 工程代码（不含 docs/design/ 原型）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 220 | 13175 | 41 | 157 | 307（apps/api/tests/test_archive_execute.py） | 50（apps/api/src/se_manager/features/archive/application/commands.py 的 `_archive_download`） | 5.8% |
| scripts | 8 | 492 | 49 | 64 | 211（scripts/degradation_report.py，第三方脚本） | 28（main） | 0.0% |
| packaging | 3 | 258 | 127 | 127 | 127（packaging/icons/make_icons.py） | 29（icons/make_icons.py 的 render） | 0.0% |

回顾：骨架 37 文件/655 SLOC → M1 66/1779 → 封面选择 69/1999 → M2 98/3505 → M3 127/5325 → M4 138/6367 →
M5 156/7880 → M6 169/8943 → M7 187/10473 → 修复轮 188/10618 → 维护轮 191/10508 → 迭代轮 205/11226 → 迭代 13 206/11628 → 迭代 14 206/11760 → 维护轮 2 207/11743 → 日志格式轮 212/12136 → 六项迭代 216/12489 → 二级类型 216/12630 → 日志两段轮 218/12879 → 归档六 bug 轮 220/13175。

归档六 bug 轮的变化（2026-10-25，m08690）：新增 `resource/application/type_choices.py`、
`resource/infrastructure/children.py`（从 repository.py 抽出二级查询，避免 356 行超限）、
`ChildResourceListView.vue`、`ArchiveChildTable.vue`、`ArchiveChildPreview.vue`，改写归档条目弹窗与确认清单，
净增约 300 行。apps 最大文件变成 `apps/api/tests/test_archive_execute.py`（307 行，测试文件不在 check_size
扫描范围内，但值得拆 helper）；业务代码最大仍是 300 行以内的 resource 模块。重复率 5.3% → 5.8%，
主要是测试里的归档用例与二级表格样板，下一步可抽测试播种 helper。

日志两段轮的变化（2026-10-25，m08376）：`core/logfmt.py` 重写为 `entry/field/changed/ref/display`，
全部 feature 的日志 builder 跟着改；新增 `download/application/transitions.py`（批量 101→102 / 102→103 从
commands.py 拆出，避免 301 行超限）、`apps/api/tests/test_log_structure.py`（4 例锁定格式）与目录打开的
`explore` 用例；apps 净增约 250 行，业务代码最大文件回落到 246 行（download/application/commands.py），
最大函数回到上限 50 行（`_archive_download`），重复率 5.2% → 5.3%（新增的日志段测试与固定列无关）。

二级类型选择轮的变化（2026-10-25）：后端 `resource/application/commands.py` 增加 `_ensure_child_type` /
`_ensure_child_type_of`，`_resolve_parent` 多一个 `type_id` 参数（文件 300 行内）；前端 `ChildItemDialog.vue`
增加类型下拉、`ResourceChildrenDialog.vue` 增加类型列，测试重写后文件数不变、净增约 140 行。
最大函数变成 `apps/web/tests/resource-children.spec.ts` 的 `describe`（50 行，正好压在上限），
业务代码最长仍是 `_archive_download`（49 行）；重复率 5.0% → 5.2%（新增测试的 mock 与弹窗表单样板），
超过 5.0% 参考线，后续可把二级弹窗与归档条目弹窗的公共表单段抽成一个字段组件。

迭代轮的变化（2026-10-25）：

- 新增 12 个后端文件（resource/application/deletion.py、archive/application/{replacement,labels,context}.py、
  features/backup 三件套、core 的测试等）与前端备份对话框、归档填写条等，净增约 700 行；
- apps 最大文件变成测试（test_archive_execute.py 264 行），业务代码里 impexp/application/preflight.py（256 行）
  与 archive/application/commands.py 仍最接近 300 行上限，继续加规则前先按对象拆文件；
- 最大函数达到 50 行（archive/application/commands.py 的 _archive_one），正好压在上限，改动时注意别再增长；
- 重复率 4.5% → 5.3%（超过 5.0% 参考线）：主要是列表页的加载/筛选样板与归档弹窗、资源表单两套相近表单；
  分页栏已收敛，下一步若要降重复率可抽 usePagedList，并考虑归档条目复用资源表单的字段组件。


六项迭代的变化（2026-10-25，版本 2.1.0）：新增 `features/resource/application/{placement,opening}.py`、
`features/download/application/logs.py`、`ChildItemDialog.vue`、`ResourceFilePathField.vue`、`DownloadTable.vue`
与两个测试文件，净增约 350 行；体积门禁失败后拆出 download/application/logs.py 与 resource 的 `_persist_new`，
最大函数与最大文件回到 49 行 / 264 行（均为既有项）。重复率 4.7% → 5.0%（新增两套「选择文件」输入与
下载/归档表格样板）；packaging 因入库 `packaging/icons/make_icons.py` 由 2 文件 103 行变为 3 文件 258 行。

日志格式轮的变化（2026-10-25）：日志文案统一后新增 `features/resource/application/logs.py`、
`features/archive/application/writer.py`（Prepared + archive_one）、`features/download/application/changes.py`
与配套测试，净增约 390 行；拆分把 `_archive_one`（原 50 行）挪进 writer.py，最大函数回落到 49 行
（archive/application/commands.py 的 `_archive_download`），apps 最大文件仍是测试文件。重复率保持 4.7%
（6 行窗口）。前端字典页列宽与 `mono-cell`/`ops-cell` 调整只改样式，未新增重复块。

迭代 14 的变化（2026-10-25）：对账改成「按资源编号匹配 + 只有存在二级资源才进目录」后，文件数没变、
净增约 130 行（`features/reconcile/application/queries.py` 拆成 `collect` / `_scan` / `_reporter` 与
`_code_index` / `_entry_code` / `_match_resource` / `_match_child` 等匹配 helper，测试也换成三个新用例）。
最大文件与最大函数没有变化（`_archive_one` 仍在 50 行上限，是下一个该拆的函数）；重复率 5.3% → 5.2%。

迭代 13 的变化（2026-10-25）：新增资源/作者/归档三个批量填写弹窗与一个测试文件，后端加批量填写命令
与对账扫描深度限制，净增约 400 行；最大文件、最大函数与重复率都没有恶化。布局与弹窗改成视口内约束后，
新增的是弹窗组件，未引入新的页面级样板。

维护轮 2 的变化（2026-10-25）：新增 `apps/web/tests/support/fixtures.ts`，把六个前端测试里重复的字典节点
字面量收敛成 `dictNode` / `resourceTypeNode` / `RESOURCE_TYPES`，净减约 20 行，重复率 5.2% → 4.7%；
`.structure-baseline.json` 已按这一版重新生成并 `--compare` 通过。默认 5 行窗口对 .vue 模板假阳性很多
（相邻窗口互相匹配），看真实重复簇请加 `--window 8 --min-occurrences 3`。

## 全仓（含 docs/design/ 设计稿工具）

- 文件 232 / SLOC 15279，单文件 p50=42、p90=159、max=1354。
- 超阈值项：docs/design/build.mjs（1354 行，函数 52、51 行，原型设计稿附带的生成脚本，不纳入工程代码预算）
  与 apps/api/tests/test_archive_execute.py（307 行，测试文件不在 check_size 扫描范围内）。
  新增业务代码仍受上表与硬门禁约束。

## 复现

```bash
python scripts/degradation_report.py apps
python scripts/degradation_report.py scripts
python scripts/degradation_report.py packaging
python scripts/degradation_report.py .          # 全仓，含 docs/design/
```

对比下一版时看的是斜率：单文件 p90、最大函数行数、重复率三项任一明显上升，就拆模块而不是调阈值。

## 二级资源独立页面轮（2026-10-25，m09127）

| 范围 | 文件数 | SLOC | 单文件 p50 | p90 | max | 最大函数 | 重复率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 227 | 13104 | 38 | 159 | 307（apps/api/tests/test_archive_execute.py） | 52（apps/web/tests/resource-children.spec.ts 的 `describe`） | 4.7% |
| scripts | 8 | 492 | 49 | 64 | 211（scripts/degradation_report.py，第三方脚本） | 28（main） | 0.0% |
| packaging | 3 | 258 | 127 | 127 | 127（packaging/icons/make_icons.py） | 29（make_icons.py 的 render） | 0.0% |

本轮把二级资源从弹窗改成独立页面 `/resources/:id/children`，删掉跨父级列表接口与两个前端组件，
新增 `ResourceChildrenView.vue`、`ArchiveReviewTable.vue`、`ArchiveChildEditor.vue`、`usePreviewCodes.ts`；
apps 文件 220 → 227、SLOC 13175 → 13104（净减，主要因为删了 `ChildResourceListView` 与 `ResourceChildrenDialog`）。
业务代码仍在 300 行内（最大 256 行 `impexp/application/preflight.py`），最大函数变成测试里的
`describe`（52 行，超 50 的参考线，下一步可把归档确认清单用例拆成两个 describe）。重复率 5.8% → 4.7%。
