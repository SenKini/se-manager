import { flushPromises } from '@vue/test-utils'
import { ElMessageBox } from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import * as confirmModule from '@/features/archive/confirm'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import ArchiveReviewTable from '@/features/archive/components/ArchiveReviewTable.vue'
import {
  batchItem,
  childBatch,
  failedBatchItem,
  mountWith,
  primeArchiveMocks,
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

const api = vi.mocked(archiveApi)

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  primeArchiveMocks()
})

describe('ArchiveReviewView 空选', () => {
  it('一条都不勾时「开始归档」禁用且不发请求', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')

    const execute = wrapper.find('[data-test="execute-archive"]')
    expect(execute.attributes('disabled')).toBeDefined()
    await execute.trigger('click')
    await flushPromises()

    expect(api.executeArchive).not.toHaveBeenCalled()
  })
})

describe('ArchiveReviewView', () => {
  it('预览编号并在归档时提交清单', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    expect(wrapper.text()).toContain('COMIC_000001')
    expect(wrapper.text()).toContain('Comic')
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    expect(api.executeArchive).toHaveBeenCalledWith(
      [expect.objectContaining({ path: 'D:/arc/Comic.zip', title: 'Comic', type_id: 201 })],
      'incremental',
    )
  })

  it('条目表单带别名与来源路径，保存后随归档提交', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    wrapper.findComponent(ArchiveReviewTable).vm.$emit('edit', batchItem)
    await flushPromises()
    expect(wrapper.text()).toContain('来源路径')
    const aliasInput = wrapper.find('[data-test="alias"]')
    await aliasInput.setValue('漫画别名')
    await wrapper.find('[data-test="item-save"]').trigger('click')
    await flushPromises()
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    expect(api.executeArchive).toHaveBeenCalledWith(
      [expect.objectContaining({ path: 'D:/arc/Comic.zip', alias: '漫画别名' })],
      'incremental',
    )
  })
})

describe('ArchiveReviewView selection', () => {
  it('含二级条目时勾选一条一级资源只选中本身', async () => {
    saveBatch(childBatch())
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await flushPromises()
    await wrapper.find('.el-table__body-wrapper input.el-checkbox__original').setValue(true)
    await flushPromises()
    expect(wrapper.text()).toContain('已选 1 / 共 1 条')
  })

  it('批量栏常驻：没勾选时按钮可见但不可点', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')

    expect(wrapper.find('.batchbar').exists()).toBe(true)
    expect(wrapper.text()).toContain('已选 0 / 共 1 条')
    expect(wrapper.get('[data-test="open-batch"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-test="clear-rows"]').attributes('disabled')).toBeDefined()
  })
})

describe('ArchiveReviewView overwrite mode', () => {
  it('覆盖模式要求每条都指定作者', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    const inputs = wrapper.findAll('.el-radio-button input')
    expect(inputs.length).toBeGreaterThan(1)
    await inputs[1]?.setValue(true)
    await flushPromises()
    await selectAllRows(wrapper)
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    expect(api.executeArchive).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('覆盖归档要求每条都选择作者')
  })
})

describe('ArchiveReviewView precheck', () => {
  it('覆盖模式确认文案用后端给的资源数与文件数', async () => {
    const confirm = vi.mocked(confirmModule)
    saveBatch({ ...batchItem, author_id: 1 })
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await wrapper.findAll('.el-radio-button input')[1]?.setValue(true)
    await flushPromises()
    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    expect(api.precheckArchive).toHaveBeenCalledWith(expect.any(Array), 'replace')
    const preview = confirm.confirmArchive.mock.calls[0]?.[2]
    expect(preview).toEqual({ authors: ['某某'], resources: 2, children: 1, files: 3 })
  })

  it('预检不通过时不发执行请求，只展示原因', async () => {
    api.precheckArchive.mockResolvedValue({
      ok: false,
      issues: [{ index: 0, title: 'Comic', reason: '源路径不存在: D:/arc/Comic.zip' }],
      replace: { authors: [], resources: 0, children: 0, files: 0 },
    })
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    expect(api.executeArchive).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('源路径不存在')
    expect(wrapper.text()).toContain('预检失败')
    const row = wrapper.findAll('tbody tr').find((item) => item.text().includes('Comic'))
    expect(row?.text()).toContain('预检失败')
    expect(row?.text()).toContain('源路径不存在')
    expect(wrapper.get('[data-test="execute-archive"]').attributes('disabled')).toBeUndefined()
  })

  it('预检失败标在对应行并保留失败项勾选，编辑后可直接重试', async () => {
    api.precheckArchive.mockResolvedValue({
      ok: false,
      issues: [{ index: 1, title: 'Fail', reason: '源路径不存在' }],
      replace: null,
    })
    saveBatchItems([batchItem, failedBatchItem()])
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    const comicRow = wrapper.findAll('tbody tr').find((row) => row.text().includes('Comic'))
    const failRow = wrapper.findAll('tbody tr').find((row) => row.text().includes('Fail'))
    expect(comicRow?.text()).not.toContain('预检失败')
    expect(failRow?.text()).toContain('预检失败')
    expect(failRow?.text()).toContain('源路径不存在')
    expect(wrapper.text()).toContain('已选 2 / 共 2 条')

    await failRow!.get('[data-test="edit-item"]').trigger('click')
    await flushPromises()
    await wrapper.get('[data-test="item-save"]').trigger('click')
    await flushPromises()
    expect(wrapper.text()).not.toContain('预检失败')
    expect(wrapper.text()).toContain('已选 2 / 共 2 条')

    api.precheckArchive.mockResolvedValue({ ok: true, issues: [], replace: null })
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    expect(api.executeArchive).toHaveBeenCalledTimes(1)
  })
})

describe('ArchiveReviewView 离开确认', () => {
  it('改过清单后返回扫描页要先确认，取消则留在本页', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm').mockRejectedValue(new Error('cancel'))
    saveBatch(batchItem)
    const { wrapper, router } = await mountWith(ArchiveReviewView, '/archive/review')
    wrapper.findComponent(ArchiveReviewTable).vm.$emit('edit', batchItem)
    await flushPromises()
    await wrapper.get('[data-test="item-save"]').trigger('click')
    await flushPromises()

    await wrapper.get('[data-test="back-scan"]').trigger('click')
    await flushPromises()

    expect(confirm).toHaveBeenCalled()
    expect(router.currentRoute.value.name).toBe('archive-review')
    confirm.mockRestore()
  })

  it('没改过清单时直接返回扫描页', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm')
    saveBatch(batchItem)
    const { wrapper, router } = await mountWith(ArchiveReviewView, '/archive/review')

    await wrapper.get('[data-test="back-scan"]').trigger('click')
    await flushPromises()

    expect(confirm).not.toHaveBeenCalled()
    expect(router.currentRoute.value.name).toBe('archive-scan')
    confirm.mockRestore()
  })
})
