import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import * as downloadApi from '@/features/download/api'
import PromoteRejectDialog from '@/features/download/components/PromoteRejectDialog.vue'
import DownloadListView from '@/features/download/pages/DownloadListView.vue'
import type { DownloadRecord } from '@/features/download/types'
import type { DictNode } from '@/features/dictionary/types'

vi.mock('@/features/download/api', () => ({
  listDownloads: vi.fn(),
  fetchDownloadStats: vi.fn(),
  getDownload: vi.fn(),
  createDownload: vi.fn(),
  updateDownload: vi.fn(),
  promoteDownloads: vi.fn(),
  deleteDownloads: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({
  listOptions: vi.fn(),
}))

const downloadMock = vi.mocked(downloadApi)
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

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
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
  })
})
