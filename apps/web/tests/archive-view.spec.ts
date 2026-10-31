import { flushPromises } from '@vue/test-utils'
import { ElMessageBox } from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import * as confirmModule from '@/features/archive/confirm'
import ArchiveDownloadsView from '@/features/archive/pages/ArchiveDownloadsView.vue'
import ArchiveEntryView from '@/features/archive/pages/ArchiveEntryView.vue'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import ArchiveReviewTable from '@/features/archive/components/ArchiveReviewTable.vue'
import {
  batchItem,
  childBatch,
  directoryDownload,
  mountWith,
  preflight,
  primeArchiveMocks,
  saveBatch,
  selectAllRows,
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

const api = vi.mocked(archiveApi)

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  primeArchiveMocks()
})

describe('ArchiveEntryView', () => {
  it('展示预检信息，两个来源都跳到各自的清单页', async () => {
    const { wrapper, router } = await mountWith(ArchiveEntryView, '/archive')
    expect(wrapper.text()).toContain('D:/arc')
    expect(wrapper.text()).toContain('可归档 1 条')

    await wrapper.find('[data-test="start-download"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('archive-downloads')
    // 入口页不再直接组清单，缓存由清单页写入。
    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()

    await router.push('/archive')
    await flushPromises()
    await wrapper.find('[data-test="start-scan"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('archive-scan')
  })

  it('数据目录没配置时两个入口都不可点', async () => {
    api.fetchPreflight.mockResolvedValue({
      ...preflight,
      data_dir: null,
      blocked_reason: '还没有设置数据目录',
    })
    const { wrapper } = await mountWith(ArchiveEntryView, '/archive')

    expect(wrapper.text()).toContain('还没有设置数据目录')
    expect(wrapper.find('[data-test="start-download"]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('[data-test="start-scan"]').attributes('disabled')).toBeDefined()
  })
})

describe('ArchiveDownloadsView', () => {
  it('勾选下载记录后进入确认清单', async () => {
    const { wrapper, router } = await mountWith(ArchiveDownloadsView, '/archive/downloads')
    expect(wrapper.text()).toContain('https://example.com/comic')

    await wrapper.find('[data-test="select-all-downloads"]').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('已选 1 / 共 1 条')

    await wrapper.find('[data-test="next-review"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('archive-review')
    const saved = sessionStorage.getItem('se-manager:archive-batch')
    expect(saved).toContain('download-1')
  })

  it('没勾选时点下一步只提示，不进确认页也不写缓存', async () => {
    const { wrapper, router } = await mountWith(ArchiveDownloadsView, '/archive/downloads')
    expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeDefined()

    await wrapper.find('[data-test="next-review"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('archive-downloads')
    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()
  })

  it('取消全选后勾选清空', async () => {
    const { wrapper } = await mountWith(ArchiveDownloadsView, '/archive/downloads')
    await wrapper.find('[data-test="select-all-downloads"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeUndefined()

    await wrapper.find('[data-test="clear-downloads"]').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('已选 0 / 共 1 条')
    expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeDefined()
  })

  it('路径是目录时标「目录」并把直接条目带进确认清单', async () => {
    api.listArchiveDownloads.mockResolvedValue({ items: [directoryDownload()], total: 1 })
    const { wrapper, router } = await mountWith(ArchiveDownloadsView, '/archive/downloads')

    expect(wrapper.find('[data-test="dir-tag"]').text()).toContain('目录')
    await wrapper.get('[data-test="select-all-downloads"]').trigger('click')
    await flushPromises()
    await wrapper.get('[data-test="next-review"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('archive-review')
    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? '{}')
    expect(saved.items[0].child_options).toHaveLength(2)
  })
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
      'download',
      [expect.objectContaining({ download_id: 1, title: 'Comic', type_id: 201 })],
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
      'download',
      [expect.objectContaining({ download_id: 1, alias: '漫画别名' })],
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

    expect(api.precheckArchive).toHaveBeenCalledWith('download', expect.any(Array), 'replace')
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
  })
})

describe('ArchiveReviewView 离开确认', () => {
  it('改过清单后返回入口要先确认，取消则留在本页', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm').mockRejectedValue(new Error('cancel'))
    saveBatch(batchItem)
    const { wrapper, router } = await mountWith(ArchiveReviewView, '/archive/review')
    wrapper.findComponent(ArchiveReviewTable).vm.$emit('edit', batchItem)
    await flushPromises()
    await wrapper.get('[data-test="item-save"]').trigger('click')
    await flushPromises()

    await wrapper.get('[data-test="back-entry"]').trigger('click')
    await flushPromises()

    expect(confirm).toHaveBeenCalled()
    expect(router.currentRoute.value.name).toBe('archive-review')
    confirm.mockRestore()
  })

  it('没改过清单时直接返回入口页', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm')
    saveBatch(batchItem)
    const { wrapper, router } = await mountWith(ArchiveReviewView, '/archive/review')

    await wrapper.get('[data-test="back-entry"]').trigger('click')
    await flushPromises()

    expect(confirm).not.toHaveBeenCalled()
    expect(router.currentRoute.value.name).toBe('archive')
    confirm.mockRestore()
  })
})
