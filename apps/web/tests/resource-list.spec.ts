import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { triggerDownload } from '@/api/download'
import { clearFilters } from '@/lib/listFilters'
import ResourceBatchDeleteDialog from '@/features/resource/components/ResourceBatchDeleteDialog.vue'
import ResourceBatchDialog from '@/features/resource/components/ResourceBatchDialog.vue'
import ResourceCardGridSource from '@/features/resource/components/ResourceCardGrid.vue?raw'
import ResourceListView from '@/features/resource/pages/ResourceListView.vue'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import * as resourceApi from '@/features/resource/api'
import type { Resource } from '@/features/resource/types'
import { animeParent, resourceFixture } from './support/resourceFixtures'
import { dictNode, resourceTypeNode, resourceTypeTree } from './support/fixtures'

vi.mock('@/features/resource/api', () => ({
  listResources: vi.fn(),
  deleteResources: vi.fn(),
  openResource: vi.fn(),
  coverUrl: (id: number) => `/api/resources/${id}/cover`,
}))

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn() }))

vi.mock('@/features/dictionary/api', () => ({ listOptions: vi.fn(), fetchTree: vi.fn() }))

vi.mock('@/api/download', () => ({
  triggerDownload: vi.fn(),
  queryString: (params: Record<string, string | number | null | undefined>) => {
    const search = new URLSearchParams()
    for (const [key, value] of Object.entries(params)) {
      if (value === undefined || value === null || value === '') continue
      search.set(key, String(value))
    }
    const text = search.toString()
    return text ? '?' + text : ''
  },
}))

const api = vi.mocked(resourceApi)
const authors = vi.mocked(authorApi)
const dictionary = vi.mocked(dictionaryApi)
const download = vi.mocked(triggerDownload)

/** 列表页默认标题不同，其余字段与共享夹具一致（R-014 用 file_type_id 区分文件/目录）。 */
function resource(overrides: Partial<Resource> = {}): Resource {
  return resourceFixture({ title: '海边的卡夫卡', ...overrides })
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

type Page = Awaited<ReturnType<typeof mountPage>>

async function toCards(wrapper: Page) {
  const radio = wrapper.findAll('.el-radio-button').find((item) => item.text() === '卡片')
  expect(radio).toBeTruthy()
  await radio!.find('input').setValue(true)
  await flushPromises()
}

function useCorrections() {
  dictionary.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 2
      ? [resourceTypeNode()]
      : [dictNode({ id: 501, parent_id: 5, depth: 2, label: '修正' })],
  )
}

function deletion(ids: number[]) {
  return {
    deleted: ids,
    cascaded: [],
    skipped: [],
    files_deleted: [],
    files_skipped: [],
  }
}

beforeEach(() => {
  vi.clearAllMocks()
  clearFilters()
  document.body.innerHTML = ''
  dictionary.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 2 ? [resourceTypeNode()] : [],
  )
  dictionary.fetchTree.mockResolvedValue({ count: 1, roots: [resourceTypeTree()] })
  authors.listAuthorOptions.mockResolvedValue([])
  api.listResources.mockResolvedValue({
    items: [resource()],
    total: 45,
    page: 1,
    size: 20,
  })
})

describe('ResourceListView 单文件一级资源', () => {
  it('文件型一级资源没有「二级」入口，目录型才有', async () => {
    api.listResources.mockResolvedValue({
      items: [animeParent({ id: 1, file_type_id: 301 }), animeParent({ id: 2, file_type_id: 302 })],
      total: 2,
      page: 1,
      size: 20,
    })
    await mountPage()

    const labels = Array.from(document.querySelectorAll('button')).map(
      (button) => button.textContent?.trim() ?? '',
    )
    expect(labels.filter((text) => text === '二级')).toHaveLength(1)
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

  it('导出带上作者与日期筛选条件', async () => {
    authors.listAuthorOptions.mockResolvedValue([{ id: 7, name: '甲作者' }])
    const wrapper = await mountPage()
    const authorSelect = wrapper.findAllComponents({ name: 'ElSelect' })[1]
    expect(authorSelect).toBeTruthy()
    authorSelect!.vm.$emit('update:modelValue', 7)
    wrapper
      .findComponent({ name: 'ElDatePicker' })
      .vm.$emit('update:modelValue', ['2024-01-01', '2024-01-31'])
    await flushPromises()

    await wrapper.find('[data-test="export"]').trigger('click')

    const calls = download.mock.calls
    const path = String(calls[calls.length - 1]?.[0] ?? '')
    expect(path).toContain('author_id=7')
    expect(path).toContain('date_from=2024-01-01')
    expect(path).toContain('date_to=2024-01-31')
  })

  it('选择修正情况后按 correction_id 重新请求', async () => {
    useCorrections()
    const wrapper = await mountPage()
    const correctionSelect = wrapper.findAllComponents({ name: 'ElSelect' })[2]
    expect(correctionSelect).toBeTruthy()
    correctionSelect!.vm.$emit('update:modelValue', 501)
    await flushPromises()

    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.objectContaining({ correction_id: 501, page: 1 }),
    )
  })
})

describe('ResourceListView 全选当前筛选结果', () => {
  it('全选后批量填写拿到全部 id 而不是当前页', async () => {
    const all = Array.from({ length: 45 }, (_, index) =>
      resource({ id: index + 1, code: `COMIC_${String(index + 1).padStart(6, '0')}` }),
    )
    api.listResources.mockImplementation(async (params = {}) => ({
      items: params.size === 200 ? all : [resource()],
      total: all.length,
      page: params.page ?? 1,
      size: params.size ?? 20,
    }))
    const wrapper = await mountPage()

    await wrapper.find('.el-table__body-wrapper input.el-checkbox__original').setValue(true)
    await flushPromises()
    expect(wrapper.text()).toContain('已选 1 条，共 45 条')

    await wrapper.find('[data-test="select-all"]').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('已选 45 条，共 45 条')

    await wrapper.find('[data-test="open-resource-batch"]').trigger('click')
    await flushPromises()

    const ids = wrapper.findComponent(ResourceBatchDialog).props('ids') as number[]
    expect(ids).toHaveLength(45)
  })
})

describe('ResourceListView 批量删除', () => {
  it('勾选两条后弹窗说明待删数量且不可恢复', async () => {
    api.listResources.mockResolvedValue({
      items: [resource({ id: 1 }), resource({ id: 2, code: 'COMIC_000002' })],
      total: 2,
      page: 1,
      size: 20,
    })
    api.deleteResources.mockResolvedValue(deletion([1, 2]))
    const wrapper = await mountPage()

    const boxes = wrapper.findAll('.el-table__body-wrapper input.el-checkbox__original')
    expect(boxes).toHaveLength(2)
    for (const box of boxes) await box.setValue(true)
    await flushPromises()

    await wrapper.find('[data-test="batch-delete"]').trigger('click')
    await flushPromises()

    const text = document.body.textContent ?? ''
    expect(text).toContain('将删除 2 条一级资源')
    expect(text).toContain('不可恢复')
  })
})

describe('ResourceBatchDeleteDialog', () => {
  it('超过 200 条时按 200 条分片串行提交', async () => {
    const ids = Array.from({ length: 250 }, (_, index) => index + 1)
    api.deleteResources.mockImplementation(async (batch: number[]) => deletion(batch))
    mount(ResourceBatchDeleteDialog, {
      props: { visible: true, ids },
      global: { plugins: [ElementPlus] },
      attachTo: document.body,
    })
    await flushPromises()

    document.querySelector<HTMLElement>('[data-test="confirm-batch-delete"]')!.click()
    await flushPromises()

    const calls = api.deleteResources.mock.calls
    expect(calls).toHaveLength(2)
    expect(calls[0]![0]).toHaveLength(200)
    expect(calls[1]![0]).toEqual(ids.slice(200))
  })
})

describe('ResourceCardGrid', () => {
  it('卡片高度固定：不再使用 1fr 行高，行高与卡片高度都取 --card-h', () => {
    expect(ResourceCardGridSource).not.toContain('grid-auto-rows: 1fr')
    expect(ResourceCardGridSource).toMatch(/--card-h:\s*\d+px/)
    expect(ResourceCardGridSource).toMatch(/grid-auto-rows:\s*var\(--card-h\)/)
    expect(ResourceCardGridSource).toMatch(/height:\s*var\(--card-h\)/)
  })

  it('封面框固定高度且裁切：竖图不会占满整张卡片', () => {
    expect(ResourceCardGridSource).toMatch(/\.cover\s*\{[^}]*overflow:\s*hidden/)
    expect(ResourceCardGridSource).toMatch(/\.cover img\s*\{[^}]*position:\s*absolute/)
    expect(ResourceCardGridSource).toMatch(/\.cover img\s*\{[^}]*object-fit:\s*cover/)
  })
})

describe('ResourceCardGrid 封面与空态', () => {
  it('封面路径为空时回退首字', async () => {
    const wrapper = await mountPage()
    await toCards(wrapper)

    expect(wrapper.find('.cover img').exists()).toBe(false)
    expect(wrapper.find('.cover').text()).toBe('海')
  })

  it('有封面时指向 /api/resources/:id/cover', async () => {
    api.listResources.mockResolvedValue({
      items: [resource({ cover_path: '/data/cover.png' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()
    await toCards(wrapper)

    expect(wrapper.find('.cover img').attributes('src')).toBe('/api/resources/1/cover')
  })

  it('图片加载失败后回退首字', async () => {
    api.listResources.mockResolvedValue({
      items: [resource({ cover_path: '/data/cover.png' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()
    await toCards(wrapper)

    await wrapper.find('.cover img').trigger('error')

    expect(wrapper.find('.cover img').exists()).toBe(false)
    expect(wrapper.find('.cover').text()).toBe('海')
  })

  it('没有匹配的资源时给出空态文案', async () => {
    api.listResources.mockResolvedValue({ items: [], total: 0, page: 1, size: 20 })
    const wrapper = await mountPage()
    await toCards(wrapper)

    expect(wrapper.text()).toContain('没有匹配的资源，调整筛选或点「重置」')
  })
})
