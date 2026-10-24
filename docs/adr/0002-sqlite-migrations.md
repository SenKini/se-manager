# ADR 0002：SQLite 迁移策略

## 状态

已接受（2026-10-24）

## 背景

应用是本地单机资源管理器，数据量有限，不需要独立数据库服务。需求文档已给出建表与初始化数据 SQL。

## 决策

1. 使用 Python 标准库 `sqlite3`，连接时强制 `PRAGMA foreign_keys=ON`，日志模式 `WAL`。
2. 迁移是 `apps/api/migrations/NNNN_*.sql` 的编号脚本，按文件名排序执行，记录在 `schema_migration` 表；已执行版本不重复执行。
3. 脚本本身必须幂等（`CREATE TABLE IF NOT EXISTS`、`INSERT OR IGNORE`），时间统一存 `YYYY-MM-DD HH:MM:SS` 文本。
4. 数据库文件开发态放在用户数据目录（`platformdirs.user_data_dir`），打包后改为与 exe 同目录（便携形态，见 ADR 0004）；
   两态都可用 `SE_MANAGER_DATA_DIR` 覆盖。

## 后果

- 开发态与 Nuitka 发行态走同一套迁移逻辑，只是迁移目录不同。
- 修改表结构必须新增迁移文件，禁止改已发布的迁移。
