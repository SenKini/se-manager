import { ElMessageBox } from 'element-plus'

import type { ArchiveBatchItem, ArchiveMode, ArchiveReplacePreview } from './types'

function messageFor(
  mode: ArchiveMode,
  rows: ArchiveBatchItem[],
  replace: ArchiveReplacePreview | null,
): string {
  const childCount = rows.reduce((total, row) => total + (row.children?.length ?? 0), 0)
  if (mode === 'replace') {
    const authors = replace?.authors.length ?? new Set(rows.map((row) => row.author_id)).size
    const resources = replace?.resources ?? 0
    const files = replace?.files ?? 0
    const children = replace?.children ?? childCount
    return (
      '覆盖归档会先删除所选作者名下的全部原有资源' +
      `（共 ${authors} 位作者、${resources} 条资源（含 ${children} 条二级）及其 ${files} 个文件，不可撤销），` +
      '执行前会自动备份数据库；' +
      `再写入 ${rows.length} 条一级资源（含 ${childCount} 条二级）。确认继续？`
    )
  }
  return `即将归档 ${rows.length} 条一级资源（含 ${childCount} 条二级），编号按资源类型自动分配。确认继续？`
}

/** 归档前二次确认；覆盖模式的资源数与文件数来自后端预检（R-019）。 */
export async function confirmArchive(
  mode: ArchiveMode,
  rows: ArchiveBatchItem[],
  replace: ArchiveReplacePreview | null = null,
): Promise<boolean> {
  try {
    await ElMessageBox.confirm(messageFor(mode, rows, replace), '确认归档', {
      type: 'warning',
      confirmButtonText: '确认归档',
      cancelButtonText: '取消',
    })
    return true
  } catch {
    return false
  }
}
