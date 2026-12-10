-- ============================================================
-- 增量脚本（唯一一份，所有增量改动都写在这里）
-- ============================================================
-- 与 000N_描述.sql 的基础迁移不同，本文件在每次应用启动时都会
-- 完整执行一遍，且不写入 schema_migration 版本表。因此：
--   1. 每条语句都必须幂等（CREATE TABLE/INDEX IF NOT EXISTS、
--      INSERT OR IGNORE、先判断再 ALTER 等），重复执行不得报错；
--   2. 已发布的基础迁移只增不改；新增结构/种子一律追加到本文件，
--      同一件事只保留一条最终形态的语句，不要在文件里留历史版本；
--   3. 顺序敏感：本文件在全部基础迁移之后执行。
-- ============================================================

PRAGMA foreign_keys = ON;

-- 资源编号全局唯一：约定升级为数据库约束。
-- 0001 已建过同列普通索引 idx_resource_code 且不可修改，这里换名新建唯一索引；
-- 建索引失败说明存量有重复编号，启动前的 ensure_unique_codes 会先给出可读报错。
CREATE UNIQUE INDEX IF NOT EXISTS idx_resource_code_unique ON resource (code);

-- 下载记录只保留「未下载 / 已下载」：旧的 103（已归档）并入已下载，
-- 其余历史取值（含空状态）落回未下载，保证统计里 total = 未下载 + 已下载。
UPDATE download_record SET download_status_id = 102 WHERE download_status_id = 103;
UPDATE download_record
   SET download_status_id = 101
 WHERE download_status_id IS NULL OR download_status_id NOT IN (101, 102);

-- 字典文案同步（0002_seed 已发布不可改，这里只改取值，不动 id）。
UPDATE resource_type SET label = '未下载', value = 'undownloaded' WHERE id = 101 AND parent_id = 1;
UPDATE resource_type SET label = '已下载', value = 'downloaded'   WHERE id = 102 AND parent_id = 1;
DELETE FROM resource_type WHERE id = 103 AND parent_id = 1;
