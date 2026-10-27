import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import {
  batchItem,
  closeResult,
  failedBatchItem,
  mountWith,
  primeArchiveMocks,
  primePartialFailure,
  saveBatch,
  saveBatchItems,
} from './support/archive-fixtures'

vi.mock('@/features/archive/api', () => ({
  fetchPreflight: vi.fn(),
  listArchiveDownloads: vi.fn(),
  listArchiveSubdirs: vi.fn(),
  scanScope: vi.fn(),
  previewCodes: vi.fn(),
  precheckArchive: vi.fn(),
  executeArchive: vi.fn(),
}))

vi.mock('@/features/author/api', () => ({
  listAuthorOptions: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({
  fetchTree: vi.fn(),
  listOptions: vi.fn(),
}))

vi.mock('@/features/field/api', () => ({
  listFields: vi.fn().mockResolvedValue({ items: [], total: 0 }),
}))

vi.mock('@/features/archive/confirm', () => ({
  confirmArchive: vi.fn().mockResolvedValue(true),
}))

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  primeArchiveMocks()
})

describe('ArchiveReviewView result handling', () => {
  it('确认清单不再提供搜索筛选栏', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')

    expect(wrapper.find('input[placeholder="搜索标题 / 路径"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('重置')
    expect(wrapper.text()).toContain('增量归档')
  })

  it('关闭结果弹窗后清单只保留失败条目', async () => {
    saveBatchItems([batchItem, failedBatchItem()])
    primePartialFailure()

    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? 'null')
    expect(saved.items).toHaveLength(1)
    expect(saved.items[0].key).toBe('download-2')
    expect(wrapper.text()).toContain('Fail')
    expect(wrapper.text()).not.toContain('Comic')
  })

  it('全部成功后关闭结果弹窗会清空缓存清单', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()
    expect(wrapper.text()).toContain('一级 0 条')
  })
})
