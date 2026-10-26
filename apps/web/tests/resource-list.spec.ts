import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ResourceCardGridSource from '@/features/resource/components/ResourceCardGrid.vue?raw'
import ResourceListView from '@/features/resource/pages/ResourceListView.vue'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import * as resourceApi from '@/features/resource/api'
import type { Resource } from '@/features/resource/types'
import { resourceTypeNode } from './support/fixtures'

vi.mock('@/features/resource/api', () => ({
  listResources: vi.fn(),
  deleteResources: vi.fn(),
  openResource: vi.fn(),
}))

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn() }))

vi.mock('@/features/dictionary/api', () => ({ listOptions: vi.fn() }))

const api = vi.mocked(resourceApi)
const authors = vi.mocked(authorApi)
const dictionary = vi.mocked(dictionaryApi)

function resource(overrides: Partial<Resource> = {}): Resource {
  return {
    id: 1,
    code: 'COMIC_000001',
    title: '海边的卡夫卡',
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

async function mountPage() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/resources', name: 'resources', component: { template: '<div />' } },
      { path: '/resources/new', name: 'resource-new', component: { template: '<div />' } },
      {
        path: '/resources/:id(\\d+)/children',
        name: 'resource-children',
        component: { template: '<div />' },
      },
      { path: '/resources/:id/edit', name: 'resource-edit', component: { template: '<div />' } },
    ],
  })
  await router.push('/resources')
  await router.isReady()
  const wrapper = mount(ResourceListView, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return wrapper
}

function clickPage(number: number) {
  const target = Array.from(document.querySelectorAll<HTMLElement>('.el-pager li')).find(
    (item) => item.textContent?.trim() === String(number),
  )
  expect(target).toBeTruthy()
  target!.click()
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
  dictionary.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 2 ? [resourceTypeNode()] : [],
  )
  authors.listAuthorOptions.mockResolvedValue([])
  api.listResources.mockResolvedValue({
    items: [resource()],
    total: 45,
    page: 1,
    size: 20,
  })
})

describe('ResourceListView', () => {
  it('点击分页只切换页码，不会把页码重置回第 1 页', async () => {
    await mountPage()
    expect(api.listResources).toHaveBeenLastCalledWith(expect.objectContaining({ page: 1 }))

    clickPage(2)
    await flushPromises()

    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 2, size: 20 }),
    )
  })

  it('切到卡片视图后展示资源卡片', async () => {
    const wrapper = await mountPage()
    const cardsRadio = wrapper.findAll('.el-radio-button').find((item) => item.text() === '卡片')
    expect(cardsRadio).toBeTruthy()
    await cardsRadio!.find('input').setValue(true)
    await flushPromises()
    expect(wrapper.findAll('.card')).toHaveLength(1)
  })
})

describe('ResourceCardGrid', () => {
  it('卡片高度固定：不再使用 1fr 行高，行高与卡片高度都取 --card-h', () => {
    expect(ResourceCardGridSource).not.toContain('grid-auto-rows: 1fr')
    expect(ResourceCardGridSource).toMatch(/--card-h:\s*\d+px/)
    expect(ResourceCardGridSource).toMatch(/grid-auto-rows:\s*var\(--card-h\)/)
    expect(ResourceCardGridSource).toMatch(/height:\s*var\(--card-h\)/)
  })
})
