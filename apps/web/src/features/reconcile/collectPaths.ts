import { fetchDifferences } from './api'
import type { DiffKindFilter } from './types'

/** 后端 `limit` 上限 500（`reconcile/api.py:66-78`），分页就按这个步长走。 */
const PAGE_LIMIT = 500

/**
 * 取回「当前分类的全部」差异路径，而不是当前页那 100 条（R-028 / Q-20）。
 *
 * 结果页分页是 100 条一页，但导出差异清单拿的是全分类——两个按钮口径要一致，
 * 否则用户复制到的内容会比导出少一大截。
 */
export async function collectPaths(
  jobId: string,
  kind: DiffKindFilter,
  total: number,
): Promise<string[]> {
  const paths: string[] = []
  for (let offset = 0; offset < total; offset += PAGE_LIMIT) {
    const page = await fetchDifferences(jobId, kind, offset, PAGE_LIMIT)
    for (const item of page.items) {
      if (item.path) paths.push(item.path)
    }
  }
  return paths
}
