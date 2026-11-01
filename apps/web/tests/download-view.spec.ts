import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus, { ElMessageBox } from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import * as downloadApi from '@/features/download/api'
import DownloadTable from '@/features/download/components/DownloadTable.vue'
import PromoteRejectDialog from '@/features/download/components/PromoteRejectDialog.vue'
import DownloadListView from '@/features/download/pages/DownloadListView.vue'
import type { DownloadRecord } from '@/features/download/types'
import { resourceTypeNode as node } from './support/fixtures'

vi.mock('@/features/download/api', () => ({
  listDownloads: vi.fn(),
  fetchDownloadStats: vi.fn(),
  getDownload: vi.fn(),
  createDownload: vi.fn(),
  updateDownload: vi.fn(),
  promoteDownloads: vi.fn(),
  archiveDownloads: vi.fn(),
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
    path: null,
    status_label: '待下载',
    type_label: '漫画',
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/downloads', name: 'downloads', component: DownloadListView },
  { path: '/downloads/new', name: 'download-new', component: { template: '<div />' } },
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

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockImplementation(async (rootId: number) =>
    rootId === 1 ? [node({ id: 101, parent_id: 1, label: '待下载', depth: 2 })] : [node()],
  )
  downloadMock.fetchDownloadStats.mockResolvedValue({
    total: 2,
    pending: 1,
    downloaded: 1,
    archived: 0,
  })
  downloadMock.listDownloads.mockResolvedValue({
    items: [
      record(),
      record({
        id: 2,
        url: 'https://example.com/two',
        download_status_id: 102,
        status_label: '待归档',
        path: 'D:/downloads/two',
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

  it('渲染统计、状态与已下载路径', async () => {
    const wrapper = await mountPage()
    expect(wrapper.text()).toContain('待下载 1')
    expect(wrapper.text()).toContain('待归档 1')
    expect(wrapper.text()).toContain('https://example.com/item')
    expect(wrapper.text()).toContain('D:/downloads/two')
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

describe('PromoteRejectDialog', () => {
  it('列出整批拒绝的逐条原因', async () => {
    mount(PromoteRejectDialog, {
      attachTo: document.body,
      props: {
        visible: true,
        rejected: [
          { id: 1, url: 'https://example.com/a', reason: '未填写已下载路径' },
          { id: 2, url: 'https://example.com/b', reason: '已下载路径在磁盘上不存在' },
        ],
      },
      global: { plugins: [ElementPlus] },
    })
    await new Promise((resolve) => setTimeout(resolve, 100))
    const text = document.body.textContent ?? ''
    expect(text).toContain('整批都不会被修改')
    expect(text).toContain('未填写已下载路径')
    expect(text).toContain('已下载路径在磁盘上不存在')

    // 整批不生效，没有「重试」可点：只给一个「知道了」（R-034）。
    const ok = document.querySelector<HTMLButtonElement>('[data-test="reject-ok"]')
    expect(ok).not.toBeNull()
    expect(ok!.textContent).toContain('知道了')
    expect(text).not.toContain('逐条处理后重试')
  })
})

describe('DownloadListView 标记已归档', () => {
  it('取消确认后不调归档接口', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm').mockRejectedValue(new Error('cancel'))
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ download_status_id: 102, status_label: '待归档', path: 'D:/x' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()
    const archive = wrapper.findAll('button').find((btn) => btn.text() === '标记已归档')
    expect(archive).toBeTruthy()

    await archive!.trigger('click')
    await flushPromises()

    expect(confirm).toHaveBeenCalled()
    expect(downloadMock.archiveDownloads).not.toHaveBeenCalled()
    confirm.mockRestore()
  })
})

describe('DownloadListView 已归档只读', () => {
  it('103 行没有「编辑」，改为只读标记', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ download_status_id: 103, status_label: '已归档' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    const labels = wrapper.findAll('button').map((btn) => btn.text())
    expect(labels).not.toContain('编辑')
    expect(wrapper.find('[data-test="row-readonly"]').text()).toBe('只读')
  })

  it('102 行仍然有「编辑」', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ download_status_id: 102, status_label: '待归档', path: '/data/x' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    expect(wrapper.findAll('button').map((btn) => btn.text())).toContain('编辑')
  })

  it('即便收到 103 行的编辑事件也不跳转', async () => {
    downloadMock.listDownloads.mockResolvedValue({
      items: [record({ download_status_id: 103, status_label: '已归档' })],
      total: 1,
      page: 1,
      size: 20,
    })
    const wrapper = await mountPage()

    wrapper
      .findComponent(DownloadTable)
      .vm.$emit('edit', record({ id: 9, download_status_id: 103, status_label: '已归档' }))
    await flushPromises()

    expect(currentRouter?.currentRoute.value.name).toBe('downloads')
  })
})
