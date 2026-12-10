import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ResourceChildrenView from '@/features/resource/pages/ResourceChildrenView.vue'
import ResourceTable from '@/features/resource/components/ResourceTable.vue'
import * as resourceApi from '@/features/resource/api'
import * as fieldApi from '@/features/field/api'
import type { Resource, ResourcePage } from '@/features/resource/types'
import { mountResourcePage } from './support/mountResourcePage'
import { episodeChild, resourceFixture } from './support/resourceFixtures'

vi.mock('@/features/resource/api', () => ({
  getResource: vi.fn(),
  listChildren: vi.fn(),
  deleteResources: vi.fn(),
  updateResource: vi.fn(),
  openResource: vi.fn(),
  coverUrl: (id: number) => `/api/resources/${id}/cover`,
}))

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn(async () => []) }))

vi.mock('@/features/dictionary/api', async () => {
  const { resourceTypeTree } = await import('./support/fixtures')
  return {
    listOptions: vi.fn(async () => []),
    fetchTree: vi.fn(async () => ({ count: 1, roots: [resourceTypeTree()] })),
  }
})

vi.mock('@/features/field/api', () => ({ listFields: vi.fn(async () => []) }))

const api = vi.mocked(resourceApi)

/** 父资源默认是动画（203）；它下面只有剧集（606）这一种二级类型。 */
function parentResource(overrides: Partial<Resource> = {}): Resource {
  return resourceFixture({
    code: 'ANIME_000001',
    title: '父资源',
    type_id: 203,
    type_key: 'ANIME',
    type_label: '动画',
    ...overrides,
  })
}

function childResource(overrides: Partial<Resource> = {}): Resource {
  return parentResource({
    id: 2,
    code: 'episode_000001',
    title: '第一话',
    parent_id: 1,
    level: 1,
    ...overrides,
  })
}

function clickButton(label: string) {
  const button = Array.from(document.querySelectorAll('button')).find(
    (item) => item.textContent?.trim() === label,
  )
  button?.click()
}

function pageOf(children: Resource[], total = children.length): ResourcePage {
  return { items: children, total, page: 1, size: 20 }
}

async function mountPage(children: Resource[], parent: Partial<Resource> = {}, total?: number) {
  api.getResource.mockResolvedValue(parentResource(parent))
  api.listChildren.mockResolvedValue(pageOf(children, total))
  return mountResourcePage(ResourceChildrenView, '/resources/1/children')
}

function tabLabels(): string[] {
  return Array.from(document.querySelectorAll('.el-tabs__item')).map(
    (item) => item.textContent?.trim() ?? '',
  )
}

async function clickTab(label: string) {
  const tab = Array.from(document.querySelectorAll<HTMLElement>('.el-tabs__item')).find(
    (item) => item.textContent?.trim() === label,
  )
  expect(tab).toBeTruthy()
  tab!.click()
  await flushPromises()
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

  it('进入页面后按上级资源分页加载二级资源', async () => {
    await mountPage([childResource()])

    expect(api.getResource).toHaveBeenCalledWith(1)
    expect(api.listChildren).toHaveBeenCalledWith(1, expect.objectContaining({ page: 1, size: 20 }))
    expect(document.body.textContent).toContain('episode_000001')
    expect(document.body.textContent).toContain('第一话')
    expect(document.body.textContent).toContain('共 1 条二级资源')
  })

  it('点编辑后跳到与新增相同的二级资源表单页', async () => {
    const { router } = await mountPage([childResource({ id: 3, title: '第一集', type_id: 606 })])
    clickButton('编辑')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('resource-edit')
    expect(router.currentRoute.value.params.id).toBe('3')
  })

  it('按总数分页，翻页后按新页码请求', async () => {
    const { wrapper } = await mountPage([childResource()], {}, 45)
    expect(wrapper.text()).toContain('第 1 / 3 页')

    document.querySelector<HTMLElement>('.el-pager li:nth-child(2)')?.click()
    await flushPromises()

    expect(api.listChildren).toHaveBeenLastCalledWith(1, expect.objectContaining({ page: 2 }))
  })
})

describe('ResourceChildrenView 与一级列表统一', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
    vi.mocked(fieldApi).listFields.mockResolvedValue([])
  })

  it('没有类型与作者下拉，分类与扩展列交给 tab', async () => {
    const { wrapper } = await mountPage([])
    const placeholders = wrapper
      .findAllComponents({ name: 'ElSelect' })
      .map((item) => item.props('placeholder'))

    expect(placeholders).not.toContain('全部类型')
    expect(placeholders).not.toContain('全部作者')
    expect(placeholders).toContain('全部修正')
    expect(tabLabels()).toEqual(['全部', '剧集'])
  })

  it('切到某分类后按 type_id 请求并追加扩展列', async () => {
    vi.mocked(fieldApi).listFields.mockResolvedValue([
      {
        id: 706,
        type_id: 606,
        key: 'episode_no',
        label: '集号',
        type: 'text',
        sort_order: 0,
        value_count: 1,
      },
    ])
    const extra = {
      field_id: 706,
      field_key: 'episode_no',
      field_label: '集号',
      field_type: 'text',
      value: 'E-01',
    }
    const { wrapper } = await mountPage([{ ...episodeChild(), extras: [extra] }], {
      file_type_id: 302,
    })
    expect(vi.mocked(fieldApi).listFields).not.toHaveBeenCalled()

    await clickTab('剧集')

    expect(api.listChildren).toHaveBeenLastCalledWith(
      1,
      expect.objectContaining({ type_id: 606, page: 1 }),
    )
    expect(vi.mocked(fieldApi).listFields).toHaveBeenCalledWith(606)
    expect(wrapper.text()).toContain('集号')
    expect(wrapper.text()).toContain('E-01')
  })
})

describe('ResourceChildrenView 批量操作', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    document.body.innerHTML = ''
  })

  it('勾选后出现批量条，含批量填写与批量删除', async () => {
    const row = childResource()
    const { wrapper } = await mountPage([row])

    wrapper.findComponent(ResourceTable).vm.$emit('selection-change', [row])
    await flushPromises()

    expect(wrapper.text()).toContain('已选 1 条')
    expect(wrapper.find('[data-test="open-resource-batch"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="batch-delete"]').exists()).toBe(true)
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
    const { wrapper, router } = await toCards([childResource({ id: 3, title: '第一集' })])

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
    const { wrapper } = await toCards([childResource({ id: 4, title: '第一话' })])
    api.listChildren.mockResolvedValue(pageOf([], 1))
    await wrapper.find('.search input').setValue('不存在')
    await new Promise((resolve) => setTimeout(resolve, 300))
    await flushPromises()
    expect(wrapper.text()).toContain('没有匹配的二级资源')
  })
})
