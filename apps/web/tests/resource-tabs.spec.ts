import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { clearFilters } from '@/lib/listFilters'
import ResourceListView from '@/features/resource/pages/ResourceListView.vue'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import * as fieldApi from '@/features/field/api'
import * as resourceApi from '@/features/resource/api'
import { mountResourcePage } from './support/mountResourcePage'
import { resourceFixture } from './support/resourceFixtures'
import { resourceTypeTree } from './support/fixtures'

vi.mock('@/features/resource/api', () => ({
  listResources: vi.fn(),
  deleteResources: vi.fn(),
  openResource: vi.fn(),
  coverUrl: (id: number) => `/api/resources/${id}/cover`,
}))

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn() }))

vi.mock('@/features/dictionary/api', () => ({ listOptions: vi.fn(), fetchTree: vi.fn() }))

vi.mock('@/features/field/api', () => ({ listFields: vi.fn() }))

const api = vi.mocked(resourceApi)
const dictionary = vi.mocked(dictionaryApi)
const authors = vi.mocked(authorApi)
const fields = vi.mocked(fieldApi)

/** 漫画（201）下的「页数」扩展字段定义。 */
const pagesField = {
  id: 11,
  type_id: 201,
  key: 'pages',
  label: '页数',
  type: 'text' as const,
  sort_order: 0,
  value_count: 1,
}

async function mountPage() {
  const { wrapper } = await mountResourcePage(ResourceListView)
  return wrapper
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

/** 分类页的数据：一条带「页数=120」扩展值的漫画。 */
function primeExtrasPage() {
  fields.listFields.mockResolvedValue([pagesField])
  api.listResources.mockResolvedValue({
    items: [
      resourceFixture({
        title: '海边的卡夫卡',
        extras: [
          {
            field_id: pagesField.id,
            field_key: pagesField.key,
            field_label: pagesField.label,
            field_type: pagesField.type,
            value: '120',
          },
        ],
      }),
    ],
    total: 1,
    page: 1,
    size: 20,
  })
}

function bodyText(): string {
  return document.body.textContent ?? ''
}

beforeEach(() => {
  vi.clearAllMocks()
  clearFilters()
  document.body.innerHTML = ''
  dictionary.listOptions.mockResolvedValue([])
  dictionary.fetchTree.mockResolvedValue({ count: 1, roots: [resourceTypeTree()] })
  authors.listAuthorOptions.mockResolvedValue([])
  fields.listFields.mockResolvedValue([])
  api.listResources.mockResolvedValue({
    items: [resourceFixture({ title: '海边的卡夫卡' })],
    total: 1,
    page: 1,
    size: 20,
  })
})

describe('ResourceListView 分类 tab', () => {
  it('默认「全部」不筛类型，也不展示扩展字段列', async () => {
    await mountPage()

    expect(tabLabels()).toEqual(['全部', '漫画', '动画'])
    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.not.objectContaining({ type_id: expect.anything() }),
    )
    expect(fields.listFields).not.toHaveBeenCalled()
    expect(bodyText()).not.toContain('页数')
  })

  it('切到某一分类后按 type_id 请求并追加扩展字段列', async () => {
    primeExtrasPage()
    await mountPage()

    await clickTab('漫画')

    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.objectContaining({ type_id: 201, page: 1 }),
    )
    expect(fields.listFields).toHaveBeenCalledWith(201)
    expect(bodyText()).toContain('页数')
    expect(bodyText()).toContain('120')
  })

  it('回到「全部」后扩展列消失', async () => {
    primeExtrasPage()
    await mountPage()

    await clickTab('漫画')
    expect(bodyText()).toContain('页数')

    await clickTab('全部')
    expect(bodyText()).not.toContain('页数')
    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.not.objectContaining({ type_id: expect.anything() }),
    )
  })
})

describe('ResourceListView 切分类后的分页', () => {
  it('切分类后回到第 1 页', async () => {
    api.listResources.mockResolvedValue({
      items: [resourceFixture()],
      total: 45,
      page: 1,
      size: 20,
    })
    await mountPage()
    const second = Array.from(document.querySelectorAll<HTMLElement>('.el-pager li')).find(
      (item) => item.textContent?.trim() === '2',
    )
    expect(second).toBeTruthy()
    second!.click()
    await flushPromises()
    expect(api.listResources).toHaveBeenLastCalledWith(expect.objectContaining({ page: 2 }))

    await clickTab('动画')

    expect(api.listResources).toHaveBeenLastCalledWith(
      expect.objectContaining({ type_id: 203, page: 1 }),
    )
  })
})
