-- 补齐目录类型「日志」（403）。
-- 需求 §3.5 的目录类型是归档 / 资源 / 日志 / 备份，0002_seed.sql 漏了 403；
-- 用 INSERT OR IGNORE 保证在已有库与空库上都能重复执行。
INSERT OR IGNORE INTO resource_type (id, parent_id, key, value, label)
VALUES (403, 4, NULL, 'log', '日志');
