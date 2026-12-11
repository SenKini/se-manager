import type { ArchiveBatchItem, ArchiveItemInput, ScanChildOption } from './types'

/** Windows 下路径大小写与分隔符差异不算不同条目。 */
export function pathKey(path: string | null | undefined): string {
  return (path ?? '').replace(/\\/g, '/').replace(/\/+$/, '').toLowerCase()
}

function joinPath(parent: string, name: string): string {
  const separator = parent.includes('\\') ? '\\' : '/'
  return parent.replace(/[\\/]+$/, '') + separator + name
}

/**
 * 把导入的一级条目并入当前清单：
 * - 同路径保留原有的 key / 大小 / 修改时间与扫描到的二级候选；
 * - 新增路径按扫描条目的默认形状补齐，二级候选与导入的二级条目合并，
 *   这样导入后仍能在编辑器里继续勾选或取消二级条目。
 */
export function mergeSheetItems(
  current: ArchiveBatchItem[],
  imported: ArchiveItemInput[],
): ArchiveBatchItem[] {
  const existing = new Map(current.map((item) => [pathKey(item.path), item]))
  return imported.map((input) => {
    const path = input.path ?? ''
    const previous = existing.get(pathKey(path))
    const children = input.children ?? []
    const options = new Map<string, ScanChildOption>(
      (previous?.child_options ?? []).map((option) => [option.name, option]),
    )
    for (const child of children) {
      if (options.has(child.name)) continue
      options.set(child.name, {
        name: child.name,
        title: child.title || child.name,
        path: joinPath(path, child.name),
        is_dir: false,
        size_bytes: 0,
      })
    }
    return {
      ...input,
      key: previous?.key ?? 'scan-' + path,
      path,
      display_path: previous?.display_path ?? path,
      size_bytes: previous?.size_bytes ?? 0,
      modified_at: previous?.modified_at ?? '',
      child_options: [...options.values()],
      children,
    }
  })
}
