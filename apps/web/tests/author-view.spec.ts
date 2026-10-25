import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import AuthorDialog from '@/features/author/components/AuthorDialog.vue'
import AuthorListView from '@/features/author/pages/AuthorListView.vue'
import type { Author } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'

vi.mock('@/features/author/api', () => ({
  listAuthors: vi.fn(),
  fetchAuthorStats: vi.fn(),
  listAuthorOptions: vi.fn(),
  getAuthor: vi.fn(),
  createAuthor: vi.fn(),
  updateAuthor: vi.fn(),
  deleteAuthors: vi.fn(),
  getAuthorDeletePreview: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({
  listOptions: vi.fn(),
}))

const authorApiMock = vi.mocked(authorApi)
const dictionaryMock = vi.mocked(dictionaryApi)

function node(overrides: Partial<DictNode> = {}): DictNode {
  return {
    id: 201,
    parent_id: 2,
    key: 'COMIC',
    value: 'comic',
    label: '漫画',
    depth: 2,
    builtin: true,
    children: [],
    ...overrides,
  }
}

function author(overrides: Partial<Author> = {}): Author {
  return {
    id: 1,
    name: '宫崎骏',
    favorite_status_id: 601,
    favorite_status_label: '完全',
    deadline: '2025-01-31',
    remark: '动画导演',
    types: [node()],
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/authors', name: 'authors', component: AuthorListView },
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
]

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/authors')
  await router.isReady()
  const wrapper = mount(AuthorListView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 6 ? [node({ id: 601, parent_id: 6, label: '完全', depth: 2 })] : [node()],
  )
  authorApiMock.fetchAuthorStats.mockResolvedValue({
    total: 3,
    complete: 1,
    partial: 1,
    unknown: 1,
    untagged: 0,
  })
  authorApiMock.listAuthors.mockResolvedValue({ items: [author()], total: 1, page: 1, size: 20 })
})

describe('AuthorListView', () => {
  it('渲染作者、类型标签与统计', async () => {
    const wrapper = await mountPage()
    const text = wrapper.text()
    expect(text).toContain('宫崎骏')
    expect(text).toContain('漫画')
    expect(text).toContain('完全')
    expect(text).toContain('完全 1')
  })

  it('删除前展示级联预览，确认后调用删除接口', async () => {
    authorApiMock.getAuthorDeletePreview.mockResolvedValue({
      author: { id: 1, name: '宫崎骏' },
      root_resources: 2,
      child_resources: 3,
      types: 1,
    })
    authorApiMock.deleteAuthors.mockResolvedValue({
      deleted: [1],
      skipped: [],
      root_resources: 2,
      child_resources: 3,
    })
    const wrapper = await mountPage()
    const remove = wrapper.findAll('button').find((btn) => btn.text() === '删除')
    expect(remove).toBeTruthy()
    await remove!.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('名下 2 条一级资源及其 3 条二级资源')
    const confirm = wrapper.findAll('button').find((btn) => btn.text() === '确认删除')
    await confirm!.trigger('click')
    await flushPromises()
    expect(authorApiMock.deleteAuthors).toHaveBeenCalledWith([1])
  })
})

describe('AuthorDialog', () => {
  it('填写名称后保存调用新增接口', async () => {
    authorApiMock.createAuthor.mockResolvedValue(author())
    const wrapper = mount(AuthorDialog, {
      props: { visible: true, author: null, types: [node()], statuses: [] },
      global: { plugins: [ElementPlus] },
      attachTo: document.body,
    })
    await new Promise((resolve) => setTimeout(resolve, 100))
    const input = document.querySelector<HTMLInputElement>('[data-test="author-name"]')
    expect(input).not.toBeNull()
    input!.value = '新房昭之'
    input!.dispatchEvent(new Event('input'))
    await flushPromises()
    const save = document.querySelector<HTMLButtonElement>('[data-test="author-save"]')
    save!.click()
    await flushPromises()
    wrapper.unmount()
    expect(authorApiMock.createAuthor).toHaveBeenCalledTimes(1)
    const payload = authorApiMock.createAuthor.mock.calls[0]![0]
    expect(payload.name).toBe('新房昭之')
  })
})
