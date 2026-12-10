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
    status_label: '未下载',
    type_label: null,
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/downloads', name: 'downloads', component: { template: '<div />' } },
  { path: '/downloads/new', name: 'download-new', component: DownloadFormView },
  { path: '/downloads/:id(\\d+)/edit', name: 'download-edit', component: DownloadFormView },
]

async function mountForm(path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(DownloadFormView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockResolvedValue([])
})

describe('DownloadFormView', () => {
  it('表单没有「已下载路径」，新增只提交链接等字段', async () => {
    const wrapper = await mountForm('/downloads/new')

    expect(wrapper.find('[data-test="path"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('已下载路径')

    await wrapper.find('[data-test="url"]').setValue('https://example.com/a')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(downloadMock.createDownload).toHaveBeenCalledWith({
      url: 'https://example.com/a',
      author: null,
      type_id: null,
      date: null,
      unzip_code: null,
      extraction_code: null,
      remark: null,
    })
  })

  it('编辑已下载记录仍可保存，状态只是展示', async () => {
    downloadMock.getDownload.mockResolvedValue({
      ...record({ download_status_id: 102, status_label: '已下载' }),
    })
    const wrapper = await mountForm('/downloads/1/edit')

    expect(wrapper.find('[data-test="status"]').text()).toBe('已下载')
    expect(wrapper.find('[data-test="save"]').attributes('disabled')).toBeUndefined()

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(downloadMock.updateDownload).toHaveBeenCalledWith(1, expect.any(Object))
  })
})
