/**
 * 文件类型字典的固定值，与后端 `features/resource/domain/models.py` 的
 * `FILE_TYPE_FILE` / `FILE_TYPE_DIRECTORY` 一一对应。
 */

/** 一级资源指向单个文件：不产生二级资源（需求 §4-014），入口要按它隐藏。 */
export const FILE_TYPE_FILE = 301
