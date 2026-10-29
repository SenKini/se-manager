import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ResourceChildrenView from '@/features/resource/pages/ResourceChildrenView.vue'
import * as resourceApi from '@/features/resource/api'
import type { Resource, ResourceChildren } from '@/features/resource/types'

vi.mock('@/features/resource/api', () => ({
  getResource: vi.fn(),
  listChildren: vi.fn(),
  deleteResources: vi.fn(),
  updateResource: vi.fn(),
  openResource: vi.fn(),
  coverUrl: (id: number) => `/api/resources/${id}/cover`,
}))

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn(async () => []) }))

vi.mock('@/features/dictionary/api', () => ({
  listOptions: vi.fn(async () => []),
  fetchTree: vi.fn(async () => ({
    count: 6,
    roots: [
      {
        id: 2,
        parent_id: null,
        key: null,
        value: null,
        label: '资源类型',
        depth: 1,
        builtin: true,
        children: [
          {
            id: 203,
            parent_id: 2,
            key: 'ANIME',
            value: 'anime',
            label: '动画',
            depth: 2,
            builtin: true,
            children: [
              {
                id: 606,
                parent_id: 203,
                key: 'episode',
                value: 'episode',
                label: '剧集',
                depth: 3,
                builtin: true,
                children: [],
              },
            ],
          },
        ],
      },
    ],
  })),
}))

vi.mock('@/features/field/api', () => ({ listFields: vi.fn(async () => []) }))

const api = vi.mocked(resourceApi)

function resource(overrides: Partial<Resource> = {}): Resource {
  return {
    id: 1,
    code: 'ANIME_000001',
    title: '父资源',
    alias: null,
    cover_path: null,
    type_id: 203,
    type_key: 'ANIME',
    type_label: '动画',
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

function clickButton(label: string) {
  const button = Array.from(document.querySelectorAll('button')).find(
    (item) => item.textContent?.trim() === label,
  )
  button?.click()
}

async function mountPage(children: Resource[], parent: Partial<Resource> = {}) {
  api.getResource.mockResolvedValue(resource(parent))
  api.listChildren.mockResolvedValue({
    items: children,
    total: children.length,
  } satisfies ResourceChildren)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/resources', name: 'resources', component: { template: '<div />' } },
      {
        path: '/resources/new',
        name: 'resource-new',
        component: { template: '<div />' },
      },
      {
        path: '/resources/:id(\\d+)/children',
        name: 'resource-children',
        component: { template: '<div />' },
      },
      {
        path: '/resources/:id(\\d+)/edit',
        name: 'resource-edit',
        component: { template: '<div />' },
      },
    ],
  })
  await router.push('/resources/1/children')
  await router.isReady()
  const wrapper = mount(ResourceChildrenView, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return { wrapper, router }
}

describe('ResourceChildrenView 单文件父资源', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('目录型父资源有「新增二级」入口', async () => {
    await mountPage([], { file_type_id: 302 })
    expect(document.querySelector('[data-test="new-child"]')).not.toBeNull()
    expect(document.querySelector('[data-test="file-parent-tip"]')).toBeNull()
  })

  it('文件型父资源不给入口并说明原因', async () => {
    await mountPage([], { file_type_id: 301 })
    expect(document.querySelector('[data-test="new-child"]')).toBeNull()
    expect(document.querySelector('[data-test="file-parent-tip"]')?.textContent).toContain(
      '该一级资源是单个文件，不支持二级资源',
    )
  })
})

describe('ResourceChildrenView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('进入页面后按上级资源加载二级资源', async () => {
    await mountPage([
      resource({ id: 2, code: 'episode_000001', title: '第一话', parent_id: 1, level: 1 }),
    ])

    expect(api.getResource).toHaveBeenCalledWith(1)
    expect(api.listChildren).toHaveBeenCalledWith(1)
    expect(document.body.textContent).toContain('episode_000001')
    expect(document.body.textContent).toContain('第一话')
    expect(document.body.textContent).toContain('共 1 条二级资源')
  })

  it('点编辑后跳到与新增相同的二级资源表单页', async () => {
    const { router } = await mountPage([
      resource({
        id: 3,
        code: 'episode_000001',
        title: '第一集',
        type_id: 606,
        type_key: 'episode',
        type_label: '剧集',
        parent_id: 1,
        level: 1,
      }),
    ])
    clickButton('编辑')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('resource-edit')
    expect(router.currentRoute.value.params.id).toBe('3')
  })
})

async function toCards(children: Resource[], parent: Partial<Resource> = {}) {
  const page = await mountPage(children, parent)
  const radio = page.wrapper.findAll('.el-radio-button').find((item) => item.text() === '卡片')
  expect(radio).toBeTruthy()
  await radio!.find('input').setValue(true)
  await flushPromises()
  return page
}

describe('ResourceChildrenView 卡片视图', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('切到卡片后按二级条目渲染卡片，点卡片进编辑页', async () => {
    const { wrapper, router } = await toCards([
      resource({ id: 3, code: 'episode_000001', title: '第一集', parent_id: 1, level: 1 }),
    ])

    const cards = wrapper.findAll('.card')
    expect(cards).toHaveLength(1)
    expect(cards[0]!.text()).toContain('第一集')
    expect(cards[0]!.text()).toContain('episode_000001')

    await cards[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('resource-edit')
    expect(router.currentRoute.value.params.id).toBe('3')
  })

  it('一条二级都没有时卡片视图给新增提示', async () => {
    const { wrapper } = await toCards([])
    expect(wrapper.text()).toContain('这个一级资源还没有二级条目')
  })

  it('有二级但筛不到时提示调整筛选', async () => {
    const { wrapper } = await toCards([resource({ id: 4, title: '第一话' })])
    await wrapper.find('.search input').setValue('不存在')
    await flushPromises()
    expect(wrapper.text()).toContain('没有匹配的二级资源')
  })
})
