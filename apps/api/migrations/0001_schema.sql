-- ============================================================
-- 资源管理 SQLite 建表脚本
-- 说明：
--   1. 所有表主键统一为 id，INTEGER PRIMARY KEY AUTOINCREMENT。
--   2. 外键字段以 *_id 命名，关联对应主表。
--   3. 资源副表中“值”的存储类型统一为 TEXT，
--      其真实数据类型（文字、日期、数字等）由 type 字段标识，供后端解析。
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- 资源类型表（树形字典，最多三级）
--   一级（parent_id 为 NULL）：字典大类，如资源类型、文件类型、下载状态；
--   二级（parent_id 指向字典大类）：字典选项，对资源类型字典即一级资源类型，
--                                  如漫画、动画，资源可直接关联；
--   三级（parent_id 指向二级节点）：二级资源类型，如漫画下的日漫、美漫，
--                                  仅资源类型字典使用。
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource_type (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id   INTEGER,                      -- 父类型id（NULL 为顶级大类）
    key         TEXT,                         -- 关键字（子级属性定义使用）
    value       TEXT,                         -- 值
    label       TEXT,                         -- 标签
    FOREIGN KEY (parent_id) REFERENCES resource_type (id)
);

-- ------------------------------------------------------------
-- 作者表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS author (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    name               TEXT NOT NULL,         -- 名称
    favorite_status_id INTEGER,               -- 收藏状态id
    deadline           TEXT,                  -- 截至日期
    remark             TEXT                   -- 备注
);

-- ------------------------------------------------------------
-- 作者-资源类型关联表（作者类型可多选，取自 resource_type 下的一级资源类型）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS author_type (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id  INTEGER NOT NULL,              -- 作者id
    type_id    INTEGER NOT NULL,              -- 资源类型id（resource_type 下一级资源类型）
    FOREIGN KEY (author_id) REFERENCES author (id) ON DELETE CASCADE,
    FOREIGN KEY (type_id)   REFERENCES resource_type (id)
);

-- ------------------------------------------------------------
-- 资源表（主表，含共有字段）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    code                TEXT NOT NULL,       -- 资源编号
    title               TEXT NOT NULL,       -- 标题
    alias               TEXT,                -- 别名
    cover_path          TEXT,                -- 封面路径
    type_id             INTEGER,             -- 类型id（关联一级或二级资源类型）
    author_id           INTEGER,             -- 作者id
    correction_id       INTEGER,             -- 修正情况id（关联修正情况字典）
    parent_id           INTEGER,             -- 父id（关联资源自身，构成树形）
    level               INTEGER DEFAULT 0,   -- 级层
    date                TEXT,                -- 日期
    file_path           TEXT,                -- 文件路径
    file_type_id        INTEGER,             -- 文件类型id
    remark              TEXT,                -- 备注
    FOREIGN KEY (type_id)       REFERENCES resource_type (id),
    FOREIGN KEY (author_id)     REFERENCES author (id),
    FOREIGN KEY (correction_id) REFERENCES resource_type (id),
    FOREIGN KEY (parent_id)     REFERENCES resource (id)
);

-- ------------------------------------------------------------
-- 资源类型扩展字段定义表
--   同一资源类型（resource_type 字典下的一级/二级资源类型）下的扩展字段统一在此定义；
--   每个资源的具体值存于 resource_extra，按 field_id 关联本表。
--   type 标识值的真实类型，如 text/date/number 等，供后端解析与校验。
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource_type_field (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id      INTEGER NOT NULL,             -- 所属资源类型id（一级或二级资源类型）
    key          TEXT NOT NULL,                -- 字段关键字（同一类型内唯一）
    label        TEXT,                          -- 字段标签
    type         TEXT NOT NULL DEFAULT 'text', -- 值类型：text/date/number 等
    sort_order   INTEGER NOT NULL DEFAULT 0,   -- 展示排序（升序）
    FOREIGN KEY (type_id) REFERENCES resource_type (id)
);

-- ------------------------------------------------------------
-- 资源扩展属性值表（副表，每个资源按类型字段定义存放具体值）
--   value 列为 TEXT；值的真实类型由 field_id 对应定义的 type 决定
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource_extra (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    resource_id  INTEGER NOT NULL,             -- 主表id
    field_id     INTEGER NOT NULL,             -- 字段定义id
    value        TEXT,                          -- 值（TEXT 存储，类型由字段定义决定）
    FOREIGN KEY (resource_id) REFERENCES resource (id) ON DELETE CASCADE,
    FOREIGN KEY (field_id)    REFERENCES resource_type_field (id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
-- 资源编号流水号序列表
--   按编号前缀（resource_type.key 或 OTHER）记录已分配的最大流水号，
--   资源删除后流水号不复用；首次出现前缀时以 resource 表现存最大号补算
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource_code_sequence (
    prefix       TEXT PRIMARY KEY,             -- 编号前缀
    last_serial  INTEGER NOT NULL DEFAULT 0    -- 已分配的最大流水号
);

-- ------------------------------------------------------------
-- 日志表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    time      TEXT NOT NULL,                 -- 时间
    type      TEXT,                          -- 类型
    content   TEXT                           -- 内容
);

-- ------------------------------------------------------------
-- 目录配置表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS config (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    path              TEXT NOT NULL,                 -- 路径
    type_id           INTEGER,                       -- 类型id
    is_main           INTEGER NOT NULL DEFAULT 0,    -- 是否主要（0 否 / 1 是）
    FOREIGN KEY (type_id) REFERENCES resource_type (id)
);

-- ------------------------------------------------------------
-- 下载记录表
--   注意：author 为下载来源署名的自由文本，不关联 author 表
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS download_record (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    url                TEXT NOT NULL,         -- 链接
    author             TEXT,                  -- 作者（非 author 表作者）
    type_id            INTEGER,               -- 类型id（关联 resource_type 表）
    date               TEXT,                  -- 日期
    unzip_code         TEXT,                  -- 解压码
    extraction_code    TEXT,                  -- 提取码
    download_status_id INTEGER,               -- 下载状态id
    remark             TEXT,                  -- 备注
    path               TEXT,                  -- 已下载路径（归档依据，绝对路径）
    FOREIGN KEY (type_id) REFERENCES resource_type (id)
);

-- ============================================================
-- 索引
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_resource_code          ON resource (code);
CREATE INDEX IF NOT EXISTS idx_resource_type_id       ON resource (type_id);
CREATE INDEX IF NOT EXISTS idx_resource_author_id     ON resource (author_id);
CREATE INDEX IF NOT EXISTS idx_resource_parent_id     ON resource (parent_id);
CREATE INDEX IF NOT EXISTS idx_resource_correction_id ON resource (correction_id);

CREATE INDEX IF NOT EXISTS idx_resource_type_parent   ON resource_type (parent_id);
CREATE INDEX IF NOT EXISTS idx_resource_extra_res     ON resource_extra (resource_id);
CREATE INDEX IF NOT EXISTS idx_resource_extra_field   ON resource_extra (field_id);

CREATE INDEX IF NOT EXISTS idx_type_field_type        ON resource_type_field (type_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_type_field_type_key
    ON resource_type_field (type_id, key);

CREATE INDEX IF NOT EXISTS idx_log_time               ON log (time);
CREATE INDEX IF NOT EXISTS idx_config_type_id         ON config (type_id);

CREATE INDEX IF NOT EXISTS idx_author_type_type       ON author_type (type_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_author_type_pair
    ON author_type (author_id, type_id);

-- 主要目录在同一资源类型内唯一（NULL 归组亦唯一）
CREATE UNIQUE INDEX IF NOT EXISTS idx_config_main_per_type
    ON config (type_id)
    WHERE is_main = 1;

CREATE INDEX IF NOT EXISTS idx_download_status_id     ON download_record (download_status_id);
CREATE INDEX IF NOT EXISTS idx_download_type_id       ON download_record (type_id);
