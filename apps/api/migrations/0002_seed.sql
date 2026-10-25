-- ============================================================
-- 资源管理 SQLite 初始化数据脚本
-- 说明：
--   1. 依赖先执行 0001_schema.sql 完成建表。
--   2. 仅初始化 resource_type 字典数据：
--      顶级大类 parent_id 为 NULL；其下选项 parent_id 指向所属大类。
--   3. 使用显式固定 id，便于选项通过父 id 关联，也供既有前端逻辑引用。
--   4. 使用 INSERT OR IGNORE 幂等导入：
--      仅补齐缺失的字典行，不更新、不删除任何已有记录，
--      避免用户修改过的 label/key/value 等字段在应用启动时被覆盖，
--      也避免业务数据（config/resource 等）外键引用受阻。
--   5. resource_type_field 为资源类型扩展字段定义（挂在具体一级/二级资源类型上）：
--      剧集(606) 集号；AV(204) 演员、番号；游戏(205) 版本。
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- 顶级大类（id 1~6，parent_id 为 NULL）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (1, NULL, 'download_status', NULL, '下载状态'),
    (2, NULL, 'resource_type',   NULL, '资源类型'),
    (3, NULL, 'file_type',       NULL, '文件类型'),
    (4, NULL, 'config_type',     NULL, '目录类型'),
    (5, NULL, 'correction',      NULL, '修正情况'),
    (6, NULL, 'favorite_status', NULL, '收藏状态');

-- ------------------------------------------------------------
-- 下载状态（父 id = 1）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (101, 1, NULL, 'pending_download', '待下载'),
    (102, 1, NULL, 'pending_archive',  '待归档'),
    (103, 1, NULL, 'archived',         '已归档');

-- ------------------------------------------------------------
-- 资源类型（父 id = 2）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (201, 2, 'COMIC',  'comic',  '漫画'),
    (202, 2, 'DOUJIN', 'doujin', '同人'),
    (203, 2, 'ANIME',  'anime',  '动画'),
    (204, 2, 'AV',     'av',     'AV'),
    (205, 2, 'GAME',   'game',   '游戏');

-- ------------------------------------------------------------
-- 二级资源类型（父 id 指向所属一级资源类型）
--   剧集 id 606 为固定 id，key 取 episode（二级资源编号前缀取自身 key），
--   旧库迁移脚本（backend/src/core/legacy-mapper.js）按同一 id 补齐，勿改动。
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (606, 203, 'episode', 'episode', '剧集');

-- ------------------------------------------------------------
-- 文件类型（父 id = 3）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (301, 3, NULL, 'file',   '文件'),
    (302, 3, NULL, 'folder', '文件夹');

-- ------------------------------------------------------------
-- 目录类型（父 id = 4）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (401, 4, NULL, 'archive',  '归档'),
    (402, 4, NULL, 'resource', '资源'),
    (403, 4, NULL, 'log',      '日志'),
    (404, 4, NULL, 'backup',   '备份');

-- ------------------------------------------------------------
-- 修正情况（父 id = 5）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (501, 5, NULL, 'corrected',    '修正'),
    (502, 5, NULL, 'uncorrected',  '无修正'),
    (503, 5, NULL, 'ai_patch',     '补丁修正');

-- ------------------------------------------------------------
-- 收藏状态（父 id = 6）
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label) VALUES
    (601, 6, NULL, 'complete', '完全'),
    (602, 6, NULL, 'partial',  '部分'),
    (603, 6, NULL, 'unknown',  '未知');

-- ------------------------------------------------------------
-- 资源类型扩展字段定义（id 700 起为本脚本保留区间）
--   挂在具体一级/二级资源类型上：
--     剧集(606)：episode_no 集号（动画 203 下的二级资源类型，集号属于剧集）
--     AV(204)：  actor 演员、code 番号
--     游戏(205)：version 版本
-- ------------------------------------------------------------
INSERT OR IGNORE INTO resource_type_field (id, type_id, key, label, type, sort_order) VALUES
    (701, 204, 'actor',      '演员', 'text',   0),
    (702, 204, 'code',       '番号', 'text',   1),
    (703, 205, 'version',    '版本', 'text',   0),
    (706, 606, 'episode_no', '集号', 'text',   0);
