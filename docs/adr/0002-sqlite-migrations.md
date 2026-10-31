# ADR 0002：SQLite 迁移策略

## 状态

已接受（2026-10-24）

## 背景

应用是本地单机资源管理器，数据量有限，不需要独立数据库服务。

## 决策

1. 使用 Python 标准库 `sqlite3`，连接时强制 `PRAGMA foreign_keys=ON`，日志模式 `WAL`。
2. 基础迁移只有 `0001_schema.sql`（建表与索引）与 `0002_seed.sql`（种子数据）：按文件名排序执行一次，记录在 `schema_migration` 表。
3. 其余增量改动集中在唯一的 `incremental.sql`：每次启动完整执行、不写版本表，因此必须全量幂等；同一件事只保留最终形态。幂等写法（`CREATE TABLE IF NOT EXISTS`、`INSERT OR IGNORE`、先判断再 `ALTER`），时间统一存 `YYYY-MM-DD HH:MM:SS` 文本。
4. 数据库文件开发态放仓库内 `build/data`，打包后与外层 exe 同目录（见 ADR 0004），两态都可用 `SE_MANAGER_DATA_DIR` 覆盖。

## 后果

- 开发态与 Nuitka 发行态走同一套迁移逻辑，只是迁移目录不同。
- 修改表结构写 `incremental.sql`，禁止改已发布的基础迁移；删掉或改写旧语句对已有库不生效，改结构只能追加兼容语句。
