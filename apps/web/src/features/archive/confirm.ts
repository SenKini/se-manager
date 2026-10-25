import { ElMessageBox } from 'element-plus'

import type { ArchiveBatchItem, ArchiveMode } from './types'

function messageFor(mode: ArchiveMode, rows: ArchiveBatchItem[]): string {
  const childCount = rows.reduce((total, row) => total + (row.children?.length ?? 0), 0)
  if (mode === 'replace') {
    const authors = new Set(rows.map((row) => row.author_id).filter(Boolean))
    return (
      `覆盖归档会先删除所选作者名下的全部原有资源（共 ${authors.size} 位作者，不可撤销），` +
      `再写入 ${rows.length} 条一级资源（含 ${childCount} 条二级）。确认继续？`
    )
  }
  return `即将归档 ${rows.length} 条一级资源（含 ${childCount} 条二级），编号按资源类型自动分配。确认继续？`
}

/** 归档前二次确认；返回 true 表示用户确认。 */
export async function confirmArchive(
  mode: ArchiveMode,
  rows: ArchiveBatchItem[],
): Promise<boolean> {
  try {
    await ElMessageBox.confirm(messageFor(mode, rows), '确认归档', {
      type: 'warning',
      confirmButtonText: '确认归档',
      cancelButtonText: '取消',
    })
    return true
  } catch {
    return false
  }
}
