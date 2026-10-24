-- 下载记录增加「已下载路径」列；归档以该路径为依据。
ALTER TABLE download_record ADD COLUMN path TEXT;
