import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ArchiveResultDialog from '@/features/archive/components/ArchiveResultDialog.vue'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import { pruneItems, removeKeys } from '@/features/archive/useArchiveResult'
import {
  batchItem,
  closeResult,
  failedBatchItem,
  mountWith,
  primeArchiveMocks,
  primeFailures,
  primePartialFailure,
  saveBatch,
  saveBatchItems,
  selectAllRows,
} from './support/archive-fixtures'

vi.mock('@/features/archive/api', () => ({
  previewCodes: vi.fn(),
  precheckArchive: vi.fn(),
  executeArchive: vi.fn(),
  archiveTemplatePath: vi.fn(() => '/impexp/archive/template'),
  archiveSheetContent: vi.fn(),
  exportArchiveSheet: vi.fn(),
  preflightArchiveSheet: vi.fn(),
  importArchiveSheet: vi.fn(),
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

type Mounted = Awaited<ReturnType<typeof mountWith>>

async function goResources(wrapper: Mounted['wrapper']): Promise<void> {
  const dialog = wrapper.findComponent(ArchiveResultDialog)
  const done = dialog.findAll('button').find((button) => button.text() === '查看资源列表')
  expect(done).toBeDefined()
  await done!.trigger('click')
  await flushPromises()
}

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
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? 'null')
    expect(saved.items).toHaveLength(1)
    expect(saved.items[0].key).toBe('scan-2')
    expect(wrapper.text()).toContain('Fail')
    expect(wrapper.text()).not.toContain('Comic')
    expect(wrapper.text()).toContain('已选 1 / 共 1 条')
    expect(wrapper.get('[data-test="execute-archive"]').attributes('disabled')).toBeUndefined()
  })

  it('全部成功后关闭结果弹窗会清空缓存清单', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()
    expect(wrapper.text()).toContain('一级 0 条')
  })
})

describe('ArchiveResultDialog', () => {
  it('覆盖归档结果展示自动备份路径', async () => {
    const wrapper = mount(ArchiveResultDialog, {
      props: {
        visible: true,
        result: {
          mode: 'replace' as const,
          replaced: 1,
          backup: 'D:/bak/se-manager_20260101.db',
          succeeded: 1,
          failed: 0,
          items: [],
          errors: [],
        },
      },
      global: { plugins: [ElementPlus] },
      attachTo: document.body,
    })
    await flushPromises()

    expect(document.body.textContent).toContain('已自动备份数据库')
    expect(document.body.textContent).toContain('D:/bak/se-manager_20260101.db')
    wrapper.unmount()
  })
})

describe('useArchiveResult 原语', () => {
  it('pruneItems 的 failedKeys 只含失败项', () => {
    const items = [batchItem, failedBatchItem()]
    const result = {
      succeeded: 1,
      failed: 1,
      items: [],
      errors: [{ index: 1, title: 'Fail', reason: '源路径不存在' }],
    }

    const outcome = pruneItems(items, items, result)

    expect(outcome.items.map((row) => row.key)).toEqual(['scan-2'])
    expect(outcome.failedKeys).toEqual(['scan-2'])
    expect(outcome.shouldClear).toBe(false)
  })

  it('removeKeys 只删给定 key，其它字段原样保留', () => {
    const items = [batchItem, failedBatchItem()]

    const kept = removeKeys(items, ['scan-2'])

    expect(kept).toEqual([batchItem])
    expect(items).toHaveLength(2)
  })
})

describe('ArchiveReviewView 失败项移除', () => {
  it('部分失败后失败行带「失败」标记与「移除」按钮', async () => {
    saveBatchItems([batchItem, failedBatchItem()])
    primePartialFailure()
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    const failRow = wrapper.findAll('tbody tr').find((row) => row.text().includes('Fail'))
    expect(failRow?.text()).toContain('失败')
    expect(wrapper.findAll('[data-test="remove-item"]')).toHaveLength(1)
  })

  it('移除失败行后它不再进缓存，其余失败项保持勾选可直接重试', async () => {
    const second = failedBatchItem({ key: 'scan-3', title: 'Fail2' })
    saveBatchItems([batchItem, failedBatchItem(), second])
    primeFailures([1, 2])
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    await closeResult(wrapper)

    expect(wrapper.findAll('[data-test="remove-item"]')).toHaveLength(2)
    await wrapper.findAll('[data-test="remove-item"]')[0]!.trigger('click')
    await flushPromises()

    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? 'null')
    expect(saved.items.map((row: { key: string }) => row.key)).toEqual(['scan-3'])
    expect(wrapper.findAll('[data-test="remove-item"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('已选 1 / 共 1 条')
    expect(wrapper.find('[data-test="execute-archive"]').attributes('disabled')).toBeUndefined()
  })
})

describe('ArchiveReviewView 结果跳转清理', () => {
  it('部分失败后点「查看资源列表」，缓存里只剩失败项', async () => {
    saveBatchItems([batchItem, failedBatchItem()])
    primePartialFailure()
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    await goResources(wrapper)

    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? 'null')
    expect(saved.items).toHaveLength(1)
    expect(saved.items[0].key).toBe('scan-2')
  })

  it('全部成功后点「查看资源列表」，缓存被清空', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    await goResources(wrapper)

    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()
  })
})
