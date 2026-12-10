import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as reconcileApi from '@/features/reconcile/api'
import { collectPaths } from '@/features/reconcile/collectPaths'
import { KIND_FILE_MISSING } from '@/features/reconcile/types'

vi.mock('@/features/reconcile/api', () => ({ fetchDifferences: vi.fn() }))

const api = vi.mocked(reconcileApi)

beforeEach(() => {
  vi.clearAllMocks()
})

describe('collectPaths', () => {
  it('超过一页时分多次请求并合并路径', async () => {
    api.fetchDifferences.mockImplementation(async (_jobId, _kind, offset) => ({
      kind: KIND_FILE_MISSING,
      kind_label: '文件缺失',
      items: [{ kind: KIND_FILE_MISSING, code: null, title: null, path: `p${offset}`, reason: '' }],
      total: 1200,
      offset,
      limit: 500,
    }))

    const paths = await collectPaths('job-1', KIND_FILE_MISSING, 1200)

    expect(api.fetchDifferences).toHaveBeenCalledTimes(3)
    expect(api.fetchDifferences).toHaveBeenLastCalledWith('job-1', KIND_FILE_MISSING, 1000, 500)
    expect(paths).toEqual(['p0', 'p500', 'p1000'])
  })

  it('一条都没有时不发请求', async () => {
    const paths = await collectPaths('job-1', KIND_FILE_MISSING, 0)

    expect(paths).toEqual([])
    expect(api.fetchDifferences).not.toHaveBeenCalled()
  })
})
