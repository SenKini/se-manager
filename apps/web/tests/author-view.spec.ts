import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import DateField from '@/components/DateField.vue'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import AuthorDialog from '@/features/author/components/AuthorDialog.vue'
import AuthorTable from '@/features/author/components/AuthorTable.vue'
import AuthorListView from '@/features/author/pages/AuthorListView.vue'
import type { Author } from '@/features/author/types'
import { resourceTypeNode as node } from './support/fixtures'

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
  const wrapper = mount(AuthorListView, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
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

  it('点列头排序后带上 sort_by / sort_order 重新请求', async () => {
    const wrapper = await mountPage()
    wrapper.findComponent(AuthorTable).vm.$emit('sort-change', {
      prop: 'deadline',
      order: 'descending',
    })
    await flushPromises()

    expect(authorApiMock.listAuthors).toHaveBeenLastCalledWith(
      expect.objectContaining({ sort_by: 'deadline', sort_order: 'desc', page: 1 }),
    )
  })

  it('删除前展示级联预览，确认后调用删除接口', async () => {
    authorApiMock.getAuthorDeletePreview.mockResolvedValue({
      author: { id: 1, name: '宫崎骏' },
      root_resources: 2,
      child_resources: 3,
      types: 1,
      files: 4,
    })
    authorApiMock.deleteAuthors.mockResolvedValue({
      deleted: [1],
      skipped: [],
      root_resources: 2,
      child_resources: 3,
      files_deleted: [],
      files_skipped: [],
    })
    const wrapper = await mountPage()
    const remove = wrapper.findAll('button').find((btn) => btn.text() === '删除')
    expect(remove).toBeTruthy()
    await remove!.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('将删除 2 条一级 / 3 条二级 / 4 个文件')
    expect(wrapper.text()).toContain('名下 2 条一级资源及其 3 条二级资源')
    const confirm = wrapper.findAll('button').find((btn) => btn.text() === '确认删除')
    await confirm!.trigger('click')
    await flushPromises()
    expect(authorApiMock.deleteAuthors).toHaveBeenCalledWith([1])
  })
})

describe('AuthorListView 空字段作者', () => {
  it('从列表打开 deadline=null 的作者，保存后列表刷新', async () => {
    authorApiMock.listAuthors.mockResolvedValue({
      items: [author({ deadline: null, remark: null })],
      total: 1,
      page: 1,
      size: 20,
    })
    authorApiMock.updateAuthor.mockResolvedValue(author({ deadline: null, remark: null }))
    const wrapper = await mountPage()
    const callsBefore = authorApiMock.listAuthors.mock.calls.length

    const edit = wrapper.findAll('button').find((btn) => btn.text() === '编辑')
    expect(edit).toBeTruthy()
    await edit!.trigger('click')
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 100))

    const save = document.querySelector<HTMLButtonElement>('[data-test="author-save"]')
    expect(save).not.toBeNull()
    save!.click()
    await flushPromises()

    expect(authorApiMock.updateAuthor).toHaveBeenCalledTimes(1)
    expect(authorApiMock.updateAuthor.mock.calls[0]![1]).toMatchObject({
      deadline: null,
      remark: null,
    })
    expect(authorApiMock.listAuthors.mock.calls.length).toBeGreaterThan(callsBefore)
  })
})

async function mountDialog(source: Author | null) {
  const wrapper = mount(AuthorDialog, {
    props: { visible: true, author: source, types: [node()], statuses: [] },
    global: { plugins: [ElementPlus] },
    attachTo: document.body,
  })
  await new Promise((resolve) => setTimeout(resolve, 100))
  return wrapper
}

function clickSave() {
  const save = document.querySelector<HTMLButtonElement>('[data-test="author-save"]')
  expect(save).not.toBeNull()
  save!.click()
}

describe('AuthorDialog', () => {
  it('填写名称后保存调用新增接口', async () => {
    authorApiMock.createAuthor.mockResolvedValue(author())
    const wrapper = await mountDialog(null)
    const input = document.querySelector<HTMLInputElement>('[data-test="author-name"]')
    expect(input).not.toBeNull()
    input!.value = '新房昭之'
    input!.dispatchEvent(new Event('input'))
    await flushPromises()
    clickSave()
    await flushPromises()
    wrapper.unmount()
    expect(authorApiMock.createAuthor).toHaveBeenCalledTimes(1)
    const payload = authorApiMock.createAuthor.mock.calls[0]![0]
    expect(payload.name).toBe('新房昭之')
  })

  it('编辑 deadline/remark 为 null 的作者能保存并提交空值', async () => {
    authorApiMock.updateAuthor.mockResolvedValue(author({ deadline: null, remark: null }))
    const wrapper = await mountDialog(author({ deadline: null, remark: null }))
    clickSave()
    await flushPromises()
    wrapper.unmount()

    expect(authorApiMock.updateAuthor).toHaveBeenCalledTimes(1)
    const payload = authorApiMock.updateAuthor.mock.calls[0]![1]
    expect(payload).toMatchObject({ deadline: null, remark: null })
  })
})

describe('AuthorDialog 日期兜底', () => {
  it('回显的非法截至日期会拦住保存', async () => {
    const wrapper = await mountDialog(author({ deadline: '2025-02-30' }))
    // 日期控件可能已把脏值规范化掉，这里重新写回，确保提交时表单里确实是这个值。
    wrapper.findComponent(DateField).vm.$emit('update:modelValue', '2025-02-30')
    await flushPromises()
    clickSave()
    await flushPromises()

    expect(authorApiMock.updateAuthor).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('日期不合法：2025-02-30')
    wrapper.unmount()
  })
})
