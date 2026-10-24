# ADR 0001：monorepo 与 feature 分层

## 状态

已接受（2026-10-24）

## 背景

项目是单机运行的桌面型 Web 应用：Python 后端 + Vue3 前端 + SQLite，最终由 Nuitka 打成免安装目录。需要一个仓库同时容纳两端，并让业务按功能而不是技术层堆叠。

## 决策

1. 单仓库：`apps/api`（Python）、`apps/web`（前端）、`apps/api/migrations`（SQLite 迁移）、`packaging/nuitka`（打包）、`scripts`（工程脚本）、`docs`（ADR 与规格）。
2. 后端按 feature 垂直切分：`features/<name>/{domain,application,infrastructure}` 加 `api.py`；`api` 只做 HTTP 适配，`core` 只放跨 feature 的基础设施。
3. 依赖方向由 import-linter 强制：`api → features → core`；feature 的 domain 不得依赖 infrastructure、FastAPI 或 Starlette。
4. 根 `pyproject.toml` 只放工具配置，依赖与打包元数据留在 `apps/api/pyproject.toml`，避免根目录变成第二套安装入口。

## 后果

- 新增功能用 `pnpm run new:feature` 生成骨架，再在路由处显式注册，保持边界可见。
- 跨 feature 复用必须通过 `features/<name>/__init__.py` 暴露，禁止直接 import 内部模块。
- 工具链有两个生态，但统一由根 `package.json` 与 `pnpm run check` 收敛。
