import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as dictionaryApi from '@/features/dictionary/api'
import * as downloadApi from '@/features/download/api'
import DownloadFormView from '@/features/download/pages/DownloadFormView.vue'
import type { DownloadRecord } from '@/features/download/types'

vi.mock('@/features/download/api', () => ({
  getDownload: vi.fn(),
  createDownload: vi.fn(),
  updateDownload: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({ listOptions: vi.fn() }))

vi.mock('@/api/files', () => ({ pickDirectory: vi.fn() }))

const downloadMock = vi.mocked(downloadApi)
const dictionaryMock = vi.mocked(dictionaryApi)

function record(overrides: Partial<DownloadRecord> = {}): DownloadRecord {
  return {
    id: 1,
    url: 'https://example.com/item',
    author: null,
    type_id: null,
    date: null,
    unzip_code: null,
    extraction_code: null,
    download_status_id: 101,
    remark: null,
    path: null,
    status_label: '待下载',
    type_label: null,
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/downloads', name: 'downloads', component: { template: '<div />' } },
  { path: '/downloads/:id(\\d+)/edit', name: 'download-edit', component: DownloadFormView },
]

async function mountForm(id: number) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(`/downloads/${id}/edit`)
  await router.isReady()
  const wrapper = mount(DownloadFormView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockResolvedValue([])
})

describe('DownloadFormView 已归档只读', () => {
  it('深链进 103 记录时给出只读提示且保存被禁用', async () => {
    downloadMock.getDownload.mockResolvedValue({
      ...record({ download_status_id: 103, status_label: '已归档', path: '/data/x' }),
    })
    const wrapper = await mountForm(1)

    expect(wrapper.find('[data-test="archived-tip"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="save"]').attributes('disabled')).toBeDefined()
    expect(downloadMock.updateDownload).not.toHaveBeenCalled()
  })

  it('102 记录可以继续保存', async () => {
    downloadMock.getDownload.mockResolvedValue({
      ...record({ download_status_id: 102, status_label: '待归档', path: '/data/x' }),
    })
    const wrapper = await mountForm(1)

    expect(wrapper.find('[data-test="archived-tip"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="save"]').attributes('disabled')).toBeUndefined()
  })
})
