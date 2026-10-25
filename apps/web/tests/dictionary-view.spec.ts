import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import DictionaryView from '@/features/dictionary/pages/DictionaryView.vue'
import type { DictNode } from '@/features/dictionary/types'

vi.mock('@/features/dictionary/api', () => ({
  fetchTree: vi.fn(),
  listOptions: vi.fn(),
  createItem: vi.fn(),
  updateItem: vi.fn(),
  deleteItems: vi.fn(),
}))

const api = vi.mocked(dictionaryApi)

function node(overrides: Partial<DictNode> = {}): DictNode {
  return {
    id: 1,
    parent_id: null,
    key: null,
    value: null,
    label: '大类',
    depth: 1,
    builtin: true,
    children: [],
    ...overrides,
  }
}

const tree = {
  count: 2,
  roots: [
    node({
      id: 2,
      label: '资源类型',
      children: [
        node({ id: 201, parent_id: 2, key: 'COMIC', value: 'comic', label: '漫画', depth: 2 }),
        node({ id: 202, parent_id: 2, key: 'DOUJIN', value: 'doujin', label: '同人', depth: 2 }),
      ],
    }),
    node({ id: 3, label: '文件类型' }),
  ],
}

const routes: RouteRecordRaw[] = [
  { path: '/dictionaries', name: 'dictionaries', component: DictionaryView },
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
  { path: '/logs', name: 'logs', component: { template: '<div />' } },
]

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/dictionaries')
  await router.isReady()
  const wrapper = mount(DictionaryView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

describe('DictionaryView', () => {
  it('渲染大类树与当前大类的子项', async () => {
    api.fetchTree.mockResolvedValue(tree)
    const wrapper = await mountPage()
    const text = wrapper.text()
    expect(text).toContain('资源类型')
    expect(text).toContain('文件类型')
    expect(text).toContain('漫画')
    expect(text).toContain('2 大类')
  })

  it('删除被引用的字典项时展示跳过原因', async () => {
    api.fetchTree.mockResolvedValue(tree)
    api.deleteItems.mockResolvedValue({
      deleted: [],
      skipped: [{ id: 201, label: '漫画', reason: '被资源 1 处引用' }],
    })
    const wrapper = await mountPage()
    const removeButtons = wrapper.findAll('button').filter((btn) => btn.text() === '删除')
    expect(removeButtons.length).toBeGreaterThan(0)
    await removeButtons[0]!.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('被资源 1 处引用')
    expect(api.deleteItems).toHaveBeenCalledWith([201])
  })
})
