import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { triggerDownload } from '@/api/download'
import * as archiveApi from '@/features/archive/api'
import { mergeSheetItems } from '@/features/archive/sheet'
import * as impexpApi from '@/features/impexp/api'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import {
  batchItem,
  mountWith,
  primeArchiveMocks,
  saveBatch,
} from './support/archive-fixtures'

vi.mock('@/features/archive/api', () => ({
  previewCodes: vi.fn(),
  precheckArchive: vi.fn(),
  executeArchive: vi.fn(),
  archiveTemplatePath: vi.fn(() => '/impexp/archive/template'),
  archiveSheetContent: vi.fn(async () => 'BASE64'),
  exportArchiveSheet: vi.fn(async () => undefined),
  preflightArchiveSheet: vi.fn(),
  importArchiveSheet: vi.fn(),
}))

vi.mock('@/api/download', () => ({
  triggerDownload: vi.fn(),
  downloadPost: vi.fn(async () => undefined),
  queryString: vi.fn(() => ''),
  saveBlob: vi.fn(),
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

vi.mock('@/features/impexp/api', () => ({
  downloadErrorSheet: vi.fn(async () => undefined),
}))

const api = vi.mocked(archiveApi)
const download = vi.mocked(triggerDownload)

const report = {
  kind: 'archive' as const,
  total: 2,
  valid: 1,
  children: 1,
  errors: [],
  warnings: [],
  warning_total: 0,
}

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  primeArchiveMocks()
})

async function chooseSheet(
  wrapper: Awaited<ReturnType<typeof mountWith>>['wrapper'],
  name = 'archive.xlsx',
) {
  const input = wrapper.find('[data-test="archive-sheet-file"]')
  const file = new File(['x'], name)
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  await input.trigger('change')
  await flushPromises()
}

/** 头部「清单」下拉：模板 / 导入 / 导出三个命令。 */
async function sheetCommand(
  wrapper: Awaited<ReturnType<typeof mountWith>>['wrapper'],
  command: 'template' | 'import' | 'export',
) {
  wrapper.findComponent({ name: 'ElDropdown' }).vm.$emit('command', command)
  await flushPromises()
}

describe('ArchiveReviewView 清单表格', () => {
  it('模板、导入、导出收进一个下拉按钮', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')

    const labels = wrapper.find('.acts').findAll('button').map((button) => button.text())
    expect(labels.filter((label) => label.includes('清单'))).toHaveLength(1)
    expect(labels).not.toContain('模板')
    expect(labels).not.toContain('导入清单')
    expect(labels).not.toContain('导出清单')
  })

  it('导出当前清单一级条目', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await sheetCommand(wrapper, 'export')

    expect(api.exportArchiveSheet).toHaveBeenCalledWith([
      expect.objectContaining({ path: 'D:/arc/Comic.zip', title: 'Comic', type_id: 201 }),
    ])
  })

  it('下载归档清单模板走统一模板接口', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await sheetCommand(wrapper, 'template')
    expect(download).toHaveBeenCalledWith('/impexp/archive/template')
  })

  it('预检通过后导入并替换清单', async () => {
    api.preflightArchiveSheet.mockResolvedValue(report)
    api.importArchiveSheet.mockResolvedValue({
      ...report,
      items: [
        {
          path: 'D:/arc/New.zip',
          title: 'New',
          type_id: 201,
          children: [],
        },
      ],
    })
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await chooseSheet(wrapper)

    expect(api.preflightArchiveSheet).toHaveBeenCalledWith('BASE64')
    expect(wrapper.text()).toContain('导入并替换清单')
    const apply = wrapper.find('[data-test="archive-sheet-apply"]')
    expect(apply.attributes('disabled')).toBeUndefined()
    await apply.trigger('click')
    await flushPromises()

    expect(api.importArchiveSheet).toHaveBeenCalledWith('BASE64')
    expect(wrapper.text()).toContain('New')
    const saved = JSON.parse(sessionStorage.getItem('se-manager:archive-batch') ?? '{}')
    expect(saved.items[0].path).toBe('D:/arc/New.zip')
    expect(saved.items[0].title).toBe('New')
  })

  it('预检有错误时禁用替换并列出原因', async () => {
    api.preflightArchiveSheet.mockResolvedValue({
      ...report,
      valid: 0,
      errors: [{ row: 2, message: '来源路径必须是绝对路径：arc.zip' }],
    })
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await chooseSheet(wrapper)

    expect(wrapper.text()).toContain('来源路径必须是绝对路径')
    expect(wrapper.find('[data-test="archive-sheet-apply"]').attributes('disabled')).toBeDefined()
    await wrapper.find('[data-test="archive-sheet-apply"]').trigger('click')
    await flushPromises()
    expect(api.importArchiveSheet).not.toHaveBeenCalled()

    await wrapper.find('[data-test="archive-sheet-export-errors"]').trigger('click')
    await flushPromises()
    expect(impexpApi.downloadErrorSheet).toHaveBeenCalledWith(
      'BASE64',
      [{ row: 2, message: '来源路径必须是绝对路径：arc.zip' }],
      'archive_errors.xlsx',
    )
  })

  it('解析直接失败时也能导出带整体错误的表格', async () => {
    api.preflightArchiveSheet.mockRejectedValue(new Error('缺少必填列：来源路径'))
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await chooseSheet(wrapper)

    await wrapper.find('[data-test="archive-sheet-export-errors"]').trigger('click')
    await flushPromises()

    const call = vi.mocked(impexpApi.downloadErrorSheet).mock.calls.at(-1)
    expect(call?.[0]).toBe('BASE64')
    expect(call?.[1]).toEqual([{ row: null, message: '缺少必填列：来源路径' }])
    expect(call?.[2]).toBe('archive_errors.xlsx')
  })

  it('修正后的表格可直接拖回导入窗口重新预检', async () => {
    api.preflightArchiveSheet.mockResolvedValue(report)
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await chooseSheet(wrapper)
    expect(api.preflightArchiveSheet).toHaveBeenCalledTimes(1)

    const dropped = new File(['fixed'], 'fixed-archive.xlsx')
    await wrapper.get('[data-test="archive-sheet-drop"]').trigger('drop', {
      dataTransfer: { files: [dropped] },
    })
    await flushPromises()

    expect(api.preflightArchiveSheet).toHaveBeenCalledTimes(2)
    expect(wrapper.text()).toContain('fixed-archive.xlsx')
  })

  it('导入只读文件时展示后端的读取错误', async () => {
    api.preflightArchiveSheet.mockRejectedValue(new Error('文件不是有效的 xlsx'))
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    await chooseSheet(wrapper)

    expect(wrapper.text()).toContain('文件不是有效的 xlsx')
    expect(wrapper.find('[data-test="archive-sheet-apply"]').attributes('disabled')).toBeDefined()
  })
})

describe('mergeSheetItems', () => {
  it('同路径保留扫描元数据，并合并新增的二级候选', () => {
    const existing = {
      ...batchItem,
      child_options: [
        { name: '01.mp4', title: '01', path: 'D:/arc/01.mp4', is_dir: false, size_bytes: 1 },
      ],
    }
    const [merged] = mergeSheetItems(
      [existing],
      [
        {
          path: 'd:/arc/comic.zip',
          title: '改名',
          children: [{ name: '02.mp4', title: '第二集' }],
        },
      ],
    )

    expect(merged.key).toBe('scan-1')
    expect(merged.title).toBe('改名')
    expect(merged.children?.[0]?.name).toBe('02.mp4')
    expect(merged.child_options.map((option) => option.name)).toEqual(['01.mp4', '02.mp4'])
  })

  it('新路径按清单默认形状补齐', () => {
    const [merged] = mergeSheetItems([], [{ path: 'D:/arc/New.zip', title: 'New' }])
    expect(merged.key).toBe('scan-D:/arc/New.zip')
    expect(merged.display_path).toBe('D:/arc/New.zip')
    expect(merged.size_bytes).toBe(0)
  })
})
