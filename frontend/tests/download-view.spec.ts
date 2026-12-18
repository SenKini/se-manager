import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import * as downloadApi from '@/features/download/api'
import DownloadTable from '@/features/download/components/DownloadTable.vue'
import StatusRejectDialog from '@/features/download/components/StatusRejectDialog.vue'
import DownloadListView from '@/features/download/pages/DownloadListView.vue'
import type { DownloadRecord } from '@/features/download/types'
import { resourceTypeNode as node } from './support/fixtures'

vi.mock('@/features/download/api', () => ({
  listDownloads: vi.fn(),
  fetchDownloadStats: vi.fn(),
  getDownload: vi.fn(),
  createDownload: vi.fn(),
  updateDownload: vi.fn(),
  setDownloadStatus: vi.fn(),
  deleteDownloads: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({
  listOptions: vi.fn(),
}))

const downloadMock = vi.mocked(downloadApi)
const dictionaryMock = vi.mocked(dictionaryApi)

function record(overrides: Partial<DownloadRecord> = {}): DownloadRecord {
  return {
    id: 1,
    url: 'https://example.com/item',
    author: '某某',
    type_id: 201,
    date: '2026-01-31',
    unzip_code: null,
    extraction_code: null,
    download_status_id: 101,
    remark: null,
    status_label: '未下载',
    type_label: '漫画',
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/downloads', name: 'downloads', component: DownloadListView },
  { path: '/downloads/new', name: 'download-new', component: { template: '<div />' } },
  { path: '/downloads/:id(\\d+)/edit', name: 'download-edit', component: { template: '<div />' } },
]

let currentRouter: ReturnType<typeof createRouter> | null = null

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  currentRouter = router
  await router.push('/downloads')
  await router.isReady()
  const wrapper = mount(DownloadListView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

function rowButton(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  return wrapper.findAll('button').find((button) => button.text() === label)
}

/** 批量操作栏的按钮：表格行里也有同名按钮，按 DOM 顺序会先取到行内那个。 */
function batchButton(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  const bar = wrapper.find('.batchbar')
  return bar.findAll('button').find((button) => button.text() === label)
}

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 1 ? [node({ id: 101, parent_id: 1, label: '未下载', depth: 2 })] : [node()],
  )
  downloadMock.fetchDownloadStats.mockResolvedValue({ total: 2, undownloaded: 1, downloaded: 1 })
  downloadMock.setDownloadStatus.mockResolvedValue({ updated: 1, rejected: [] })
  downloadMock.listDownloads.mockResolvedValue({
    items: [
      record(),
      record({
        id: 2,
        url: 'https://example.com/two',
        download_status_id: 102,
        status_label: '已下载',
      }),
    ],
    total: 2,
    page: 1,
    size: 20,
  })
})

describe('DownloadListView', () => {
  it('点列头排序后带上 sort_by / sort_order 重新请求', async () => {
    const wrapper = await mountPage()
    wrapper.findComponent(DownloadTable).vm.$emit('sort-change', {
      prop: 'status',
      order: 'ascending',
    })
    await flushPromises()

    expect(downloadMock.listDownloads).toHaveBeenLastCalledWith(
      expect.objectContaining({ sort_by: 'status', sort_order: 'asc', page: 1 }),
    )
  })

  it('渲染统计、状态与链接，不再有已下载路径列', async () => {
    const wrapper = await mountPage()
    expect(wrapper.text()).toContain('未下载 1')
    expect(wrapper.text()).toContain('已下载 1')
    expect(wrapper.text()).toContain('https://example.com/item')
    expect(wrapper.findAll('th').map((th) => th.text())).not.toContain('已下载路径')
    expect(downloadMock.listDownloads).toHaveBeenCalledWith(
      expect.objectContaining({ page: 1, size: 20 }),
    )
  })

  it('直接展示解压码、提取码与备注，不再有「查看」', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [
        record({
          unzip_code: 'unzip-1234',
          extraction_code: 'abcd',
          remark: '密码见群公告',
        }),
      ],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    const headers = wrapper.findAll('th').map((th) => th.text())
    expect(headers).toContain('解压码')
    expect(headers).toContain('提取码')
    expect(headers).toContain('备注')

    const text = wrapper.text()
    expect(text).toContain('unzip-1234')
    expect(text).toContain('abcd')
    expect(text).toContain('密码见群公告')
    expect(wrapper.findAll('button').map((btn) => btn.text())).not.toContain('查看')
  })
})

describe('DownloadListView 标记状态', () => {
  it('未下载的行点「标记已下载」发 102', async () => {
    const wrapper = await mountPage()

    await rowButton(wrapper, '标记已下载')?.trigger('click')
    await flushPromises()

    expect(downloadMock.setDownloadStatus).toHaveBeenCalledWith([1])
    expect(downloadMock.listDownloads).toHaveBeenCalledTimes(2)
  })

  it('已下载的行不再提供标记按钮', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ download_status_id: 102, status_label: '已下载' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    const labels = wrapper.find('.tablewrap').findAll('button').map((button) => button.text())
    expect(labels).not.toContain('标记已下载')
    expect(labels).not.toContain('标记未下载')
  })

  it('批量标记带上全部勾选的 id', async () => {
    const wrapper = await mountPage()
    wrapper
      .findComponent(DownloadTable)
      .vm.$emit('selection-change', [
        record(),
        record({ id: 2, download_status_id: 102, status_label: '已下载' }),
      ])
    await flushPromises()

    await batchButton(wrapper, '标记已下载')?.trigger('click')
    await flushPromises()

    expect(downloadMock.setDownloadStatus).toHaveBeenCalledWith([1, 2])
  })

  it('整批被拒时弹窗列出原因，不改列表', async () => {
    downloadMock.setDownloadStatus.mockResolvedValue({
      updated: 0,
      rejected: [{ id: 1, url: '', reason: '下载记录不存在' }],
    })
    const wrapper = await mountPage()

    await rowButton(wrapper, '标记已下载')?.trigger('click')
    await flushPromises()

    expect(wrapper.findComponent(StatusRejectDialog).props('visible')).toBe(true)
    expect(downloadMock.listDownloads).toHaveBeenCalledTimes(1)
  })
})

describe('StatusRejectDialog', () => {
  it('列出整批拒绝的逐条原因', async () => {
    mount(StatusRejectDialog, {
      attachTo: document.body,
      props: {
        visible: true,
        rejected: [{ id: 2, url: 'https://example.com/b', reason: '下载记录不存在' }],
      },
      global: { plugins: [ElementPlus] },
    })
    await new Promise((resolve) => setTimeout(resolve, 100))
    const text = document.body.textContent ?? ''
    expect(text).toContain('整批都不会被修改')
    expect(text).toContain('下载记录不存在')

    // 整批不生效，没有「重试」可点：只给一个「知道了」（R-034）。
    const ok = document.querySelector<HTMLButtonElement>('[data-test="reject-ok"]')
    expect(ok).not.toBeNull()
    expect(ok!.textContent).toContain('知道了')
  })
})

describe('DownloadListView 编辑入口', () => {
  it('任何状态的行都能进编辑页', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ id: 9, download_status_id: 102, status_label: '已下载' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    await rowButton(wrapper, '编辑')?.trigger('click')
    await flushPromises()

    expect(currentRouter?.currentRoute.value.name).toBe('download-edit')
  })
})
