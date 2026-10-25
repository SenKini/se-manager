import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as resourceApi from '@/features/resource/api'
import ResourceChildrenDialog from '@/features/resource/components/ResourceChildrenDialog.vue'
import type { Resource, ResourceChildren } from '@/features/resource/types'

vi.mock('@/features/resource/api', () => ({
  listChildren: vi.fn(),
  deleteResources: vi.fn(),
}))

const api = vi.mocked(resourceApi)

function resource(overrides: Partial<Resource> = {}): Resource {
  return {
    id: 1,
    code: 'COMIC_000001',
    title: '父资源',
    alias: null,
    cover_path: null,
    type_id: 201,
    type_key: 'COMIC',
    type_label: '漫画',
    author_id: null,
    author_name: null,
    correction_id: null,
    correction_label: null,
    date: null,
    file_path: null,
    file_type_id: null,
    remark: null,
    parent_id: null,
    level: 0,
    ...overrides,
  }
}

describe('ResourceChildrenDialog', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('打开后加载并展示二级资源', async () => {
    api.listChildren.mockResolvedValue({
      items: [resource({ id: 2, code: 'COMIC_000002', title: '第一话', parent_id: 1, level: 1 })],
      total: 1,
    } satisfies ResourceChildren)
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/resources', name: 'resources', component: { template: '<div />' } }],
    })
    await router.push('/resources')
    await router.isReady()

    mount(ResourceChildrenDialog, {
      attachTo: document.body,
      props: { visible: true, parent: resource() },
      global: { plugins: [router, ElementPlus] },
    })
    await flushPromises()

    expect(api.listChildren).toHaveBeenCalledWith(1)
    expect(document.body.textContent).toContain('COMIC_000002')
    expect(document.body.textContent).toContain('第一话')
  })
})
