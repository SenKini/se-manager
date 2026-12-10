import { createMemoryHistory, createRouter } from 'vue-router'
import { describe, expect, it } from 'vitest'

import { routes } from '@/router'

describe('归档路由', () => {
  it('进入 /archive 直接落在目录扫描页', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })

    await router.push('/archive')

    expect(router.currentRoute.value.name).toBe('archive-scan')
    expect(router.currentRoute.value.path).toBe('/archive/scan')
  })
})
