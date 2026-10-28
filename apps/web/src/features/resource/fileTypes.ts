/** 文件类型字典的固定值，与后端 `resource/domain/models.py:17-18` 一一对应。 */

/** 一级资源指向单个文件：不产生二级资源（R-014）。 */
export const FILE_TYPE_FILE = 301
/** 一级资源指向目录：可以挂二级资源。 */
export const FILE_TYPE_DIRECTORY = 302
