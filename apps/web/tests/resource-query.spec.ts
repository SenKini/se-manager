import { afterEach, describe, expect, it, vi } from 'vitest'

import { listResources } from '@/features/resource/api'

function stubFetch() {
  const mock = vi.fn(
    async (path: string) =>
      new Response(JSON.stringify({ items: [], total: 0, page: 1, size: 20, path }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
  )
  vi.stubGlobal('fetch', mock)
  return mock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('listResources 查询串', () => {
  it('作者与修正情况筛选都写进 URL', async () => {
    const fetchMock = stubFetch()

    await listResources({ author_id: 7, correction_id: 501, page: 2, size: 20 })

    const url = fetchMock.mock.calls[0]?.[0] ?? ''
    expect(url).toContain('page=2')
    expect(url).toContain('author_id=7')
    expect(url).toContain('correction_id=501')
  })

  it('未传的筛选项不出现在 URL 里', async () => {
    const fetchMock = stubFetch()

    await listResources({ keyword: '海边' })

    const url = fetchMock.mock.calls[0]?.[0] ?? ''
    expect(url).toContain('keyword=')
    expect(url).not.toContain('correction_id')
    expect(url).not.toContain('author_id')
  })
})
