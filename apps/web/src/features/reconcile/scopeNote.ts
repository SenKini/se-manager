import { DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE } from './types'

/**
 * 目录类型不同，五类差异该怎么读也不同（R-029 / Q-21）。
 *
 * 只解释读法，**不改差异判定**：后端 `repository.list_resources` 不看 `dir_type_id`，
 * 目录类型只决定扫描根，五类差异的定义与数量都照旧。
 */
export function scopeNote(dirTypeId: number): string {
  if (dirTypeId === DIR_TYPE_ARCHIVE) {
    return (
      '归档目录只用于扫描待归档的条目：这里的「未登记文件」多为尚未归档的条目，属预期；' +
      '「文件缺失」按资源登记的路径判定，与本次扫描哪个目录无关。'
    )
  }
  if (dirTypeId === DIR_TYPE_RESOURCE) {
    return (
      '资源目录存放已归档条目：「文件缺失」＝登记的路径在磁盘上不存在；' +
      '「未登记文件」＝目录里有、库里没登记。'
    )
  }
  return ''
}
