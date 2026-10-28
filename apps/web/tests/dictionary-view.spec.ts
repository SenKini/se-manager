import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import DictionaryView from '@/features/dictionary/pages/DictionaryView.vue'
import { dictNode as node } from './support/fixtures'

vi.mock('@/features/dictionary/api', () => ({
  fetchTree: vi.fn(),
  listOptions: vi.fn(),
  createItem: vi.fn(),
  updateItem: vi.fn(),
  deleteItems: vi.fn(),
}))

const api = vi.mocked(dictionaryApi)

const tree = {
  count: 2,
  roots: [
    node({
      id: 2,
      label: '资源类型',
      children: [
        node({
          id: 201,
          parent_id: 2,
          key: 'COMIC',
          value: 'comic',
          label: '漫画',
          depth: 2,
          builtin: false,
          children: [
            node({
              id: 606,
              parent_id: 201,
              key: 'episode',
              value: 'episode',
              label: '剧集',
              depth: 3,
              builtin: false,
            }),
          ],
        }),
        node({
          id: 202,
          parent_id: 2,
          key: 'DOUJIN',
          value: 'doujin',
          label: '同人',
          depth: 2,
          builtin: false,
        }),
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
  const wrapper = mount(DictionaryView, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return wrapper
}

function selectTreeNode(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  const button = wrapper.findAll('.tn.l2').find((item) => item.text().includes(label))
  if (!button) throw new Error(`字典树里找不到 ${label}`)
  return button
}

async function mountTree() {
  api.fetchTree.mockResolvedValue(tree)
  return mountPage()
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
})

describe('DictionaryView', () => {
  it('渲染大类树与当前大类的子项', async () => {
    const wrapper = await mountTree()
    const text = wrapper.text()
    expect(text).toContain('资源类型')
    expect(text).toContain('文件类型')
    expect(text).toContain('漫画')
    expect(text).toContain('2 大类')
  })

  it('删除被引用的字典项时展示跳过原因', async () => {
    api.deleteItems.mockResolvedValue({
      deleted: [],
      skipped: [{ id: 201, label: '漫画', reason: '被资源 1 处引用' }],
    })
    const wrapper = await mountTree()
    const removeButtons = wrapper.findAll('button').filter((btn) => btn.text() === '删除')
    expect(removeButtons.length).toBeGreaterThan(0)
    await removeButtons[0]!.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('被资源 1 处引用')
    expect(api.deleteItems).toHaveBeenCalledWith([201])
  })

  it('二级字典项上的按钮文案是「新增三级」', async () => {
    const wrapper = await mountTree()
    const addChild = wrapper.findAll('[data-test="add-child"]')
    expect(addChild).toHaveLength(2)
    expect(addChild[0]!.text()).toBe('新增三级')
  })

  it('三级字典项没有新增下级按钮', async () => {
    const wrapper = await mountTree()
    await selectTreeNode(wrapper, '漫画').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('剧集')
    expect(wrapper.findAll('[data-test="add-child"]')).toHaveLength(0)
  })

  it('属性列按层级显示「自定义」与「三级」', async () => {
    const wrapper = await mountTree()
    expect(wrapper.findAll('.el-tag').map((tag) => tag.text())).toContain('自定义')
    await selectTreeNode(wrapper, '漫画').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.el-tag').map((tag) => tag.text())).toContain('三级')
  })

  it('在二级字典项上新增时弹窗标题是「新增三级字典项」', async () => {
    const wrapper = await mountTree()
    await wrapper.findAll('[data-test="add-child"]')[0]!.trigger('click')
    await flushPromises()
    expect(document.body.textContent).toContain('新增三级字典项')
  })
})
