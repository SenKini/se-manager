import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ChildItemDialog from '@/features/resource/components/ChildItemDialog.vue'
import ResourceChildrenDialog from '@/features/resource/components/ResourceChildrenDialog.vue'
import * as resourceApi from '@/features/resource/api'
import type { Resource, ResourceChildren } from '@/features/resource/types'

vi.mock('@/features/resource/api', () => ({
  listChildren: vi.fn(),
  deleteResources: vi.fn(),
  updateResource: vi.fn(),
  openResource: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({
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

async function mountDialog(children: Resource[]) {
  api.listChildren.mockResolvedValue({
    items: children,
    total: children.length,
  } satisfies ResourceChildren)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/resources', name: 'resources', component: { template: '<div />' } }],
  })
  await router.push('/resources')
  await router.isReady()
  const wrapper = mount(ResourceChildrenDialog, {
    attachTo: document.body,
    props: { visible: true, parent: resource() },
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return wrapper
}

describe('ResourceChildrenDialog', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('打开后加载并展示二级资源', async () => {
    await mountDialog([
      resource({ id: 2, code: 'episode_000001', title: '第一话', parent_id: 1, level: 1 }),
    ])

    expect(api.listChildren).toHaveBeenCalledWith(1)
    expect(document.body.textContent).toContain('episode_000001')
    expect(document.body.textContent).toContain('第一话')
  })

  it('编辑二级资源时可以选上级类型下的二级类型', async () => {
    const wrapper = await mountDialog([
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
    await new Promise((resolve) => setTimeout(resolve, 100))

    expect(document.body.textContent).toContain('动画 / 剧集')
    wrapper.findComponent(ChildItemDialog).vm.$emit('save', {
      title: '第一集',
      type_id: 606,
      date: null,
      cover_path: null,
      remark: null,
      extras: {},
    })
    await flushPromises()

    expect(api.updateResource).toHaveBeenCalledWith(
      3,
      expect.objectContaining({ type_id: 606, title: '第一集' }),
    )
  })
})
