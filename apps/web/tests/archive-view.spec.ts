import { flushPromises } from '@vue/test-utils'
import { ElMessageBox } from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import * as confirmModule from '@/features/archive/confirm'
import ArchiveEntryView from '@/features/archive/pages/ArchiveEntryView.vue'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import ArchiveReviewTable from '@/features/archive/components/ArchiveReviewTable.vue'
import * as fieldApi from '@/features/field/api'
import {
  batchItem,
  childBatch,
  directoryDownload,
  mountWith,
  primeArchiveMocks,
  saveBatch,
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

type Mounted = Awaited<ReturnType<typeof mountWith>>

/** 确认清单默认不勾任何条目：执行前必须先「全选」（S3 语义）。 */
async function selectAllRows(wrapper: Mounted['wrapper']) {
  await wrapper.find('[data-test="select-all-rows"]').trigger('click')
  await flushPromises()
}

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  primeArchiveMocks()
})

describe('ArchiveEntryView', () => {
  it('展示预检信息并可携清单进入确认页', async () => {
    const { wrapper, router } = await mountWith(ArchiveEntryView, '/archive')
    expect(wrapper.text()).toContain('D:/arc')
    expect(wrapper.text()).toContain('https://example.com/comic')
    await wrapper.find('[data-test="entry-select-all"]').trigger('click')
    await flushPromises()
    await wrapper.find('[data-test="start-download"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('archive-review')
    const saved = sessionStorage.getItem('se-manager:archive-batch')
    expect(saved).toContain('download-1')
  })
})

describe('ArchiveEntryView 空选', () => {
  it('没勾选时点「开始归档」只提示，不进确认页也不写缓存', async () => {
    const { wrapper, router } = await mountWith(ArchiveEntryView, '/archive')
    expect(wrapper.text()).toContain('已选 0 条')

    await wrapper.find('[data-test="start-download"]').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('archive')
    expect(sessionStorage.getItem('se-manager:archive-batch')).toBeNull()
    expect(document.body.textContent).toContain('请先勾选要归档的下载记录')
  })
})

describe('ArchiveEntryView 目录型记录', () => {
  it('路径是目录时标「目录」并把直接条目带进确认清单', async () => {
    api.listArchiveDownloads.mockResolvedValue({ items: [directoryDownload()], total: 1 })
    const { wrapper, router } = await mountWith(ArchiveEntryView, '/archive')

    expect(wrapper.find('[data-test="dir-tag"]').text()).toContain('目录')
    await wrapper.get('[data-test="entry-select-all"]').trigger('click')
    await wrapper.get('[data-test="start-download"]').trigger('click')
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

describe('ArchiveReviewView child entry', () => {
  it('归档子条目保存别名与扩展字段', async () => {
    vi.mocked(fieldApi).listFields.mockResolvedValue([
      {
        id: 706,
        type_id: 606,
        key: 'episode_no',
        label: '集号',
        type: 'text',
        sort_order: 0,
        value_count: 0,
      },
    ])
    saveBatch(childBatch())
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await wrapper.find('.el-table__expand-icon').trigger('click')
    await flushPromises()
    await wrapper.get('[data-test="edit-child"]').trigger('click')
    await flushPromises()
    await wrapper.get('[data-test="alias"]').setValue('第1话')
    await wrapper.find('.extra input').setValue('01')
    await wrapper.get('[data-test="child-save"]').trigger('click')
    await flushPromises()
    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    expect(api.executeArchive).toHaveBeenCalledWith(
      'download',
      [
        expect.objectContaining({
          children: [
            expect.objectContaining({
              alias: '第1话',
              extras: [{ field_id: 706, value: '01' }],
            }),
          ],
        }),
      ],
      'incremental',
    )
  })
})

describe('ArchiveReviewView 二级作者', () => {
  it('二级条目可以逐条选作者，不选则继承一级（R-016）', async () => {
    saveBatch(childBatch())
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await wrapper.find('.el-table__expand-icon').trigger('click')
    await flushPromises()
    await wrapper.get('[data-test="edit-child"]').trigger('click')
    await flushPromises()

    // 文案与能力一致：给了下拉就说明「不选则继承」
    expect(wrapper.text()).toContain('不选则继承')
    const author = wrapper.get('[data-test="author"]')
    await author.findComponent({ name: 'ElSelect' }).vm.$emit('update:modelValue', 1)
    await flushPromises()
    await wrapper.get('[data-test="child-save"]').trigger('click')
    await flushPromises()

    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    expect(api.executeArchive).toHaveBeenCalledWith(
      'download',
      [expect.objectContaining({ children: [expect.objectContaining({ author_id: 1 })] })],
      'incremental',
    )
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
