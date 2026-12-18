/**
 * 确认清单里的「二级」相关行为：逐条编辑、逐条选作者、目录型条目拆二级。
 * 单独成文件，避免 `archive-view.spec.ts` 堆到 300 行以上。
 */

import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import ArchiveChildTable from '@/features/archive/components/ArchiveChildTable.vue'
import ArchiveReviewTable from '@/features/archive/components/ArchiveReviewTable.vue'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import * as fieldApi from '@/features/field/api'
import {
  batchItem,
  childBatch,
  mountWith,
  primeArchiveMocks,
  saveBatch,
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

vi.mock('@/features/author/api', () => ({ listAuthorOptions: vi.fn() }))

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

describe('ArchiveItemDialog 二级显示', () => {
  it('编辑时把类型改成有下级类型，二级勾选区立即出现', async () => {
    const item = {
      ...batchItem,
      type_id: 201,
      child_options: [
        { name: '01.mp4', title: '01', path: 'D:/arc/Comic/01.mp4', is_dir: false, size_bytes: 10 },
      ],
    }
    saveBatch(item)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    wrapper.findComponent(ArchiveReviewTable).vm.$emit('edit', item)
    await flushPromises()
    expect(wrapper.findComponent(ArchiveChildTable).exists()).toBe(false)

    await wrapper
      .get('[data-test="type"]')
      .findComponent({ name: 'ElSelect' })
      .vm.$emit('update:modelValue', 203)
    await flushPromises()

    expect(wrapper.findComponent(ArchiveChildTable).exists()).toBe(true)
    expect(wrapper.text()).toContain('二级条目')
  })
})

describe('ArchiveReviewView 目录型条目二级', () => {
  it('目录型记录的子条目可勾选并随归档提交（R-015 / R-036）', async () => {
    // 二级条目只在拥有二级类型的条目上出现（203 动画 → 606 剧集），201 漫画没有下级类型
    const item = {
      ...batchItem,
      type_id: 203,
      child_options: [
        { name: '01.mp4', title: '01', path: 'D:/arc/Comic/01.mp4', is_dir: false, size_bytes: 10 },
        { name: '02.mp4', title: '02', path: 'D:/arc/Comic/02.mp4', is_dir: false, size_bytes: 20 },
      ],
    }
    saveBatch(item)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    wrapper.findComponent(ArchiveReviewTable).vm.$emit('edit', item)
    await flushPromises()

    expect(wrapper.text()).toContain('二级条目')
    const childTable = wrapper.findComponent(ArchiveChildTable)
    // 表头也有一个「全选」复选框，只取表体内的两行
    const boxes = childTable.findAll('tbody input.el-checkbox__original')
    expect(boxes).toHaveLength(2)
    for (const box of boxes) await box.setValue(true)
    await flushPromises()
    await wrapper.get('[data-test="item-save"]').trigger('click')
    await flushPromises()

    await selectAllRows(wrapper)
    await wrapper.get('[data-test="execute-archive"]').trigger('click')
    await flushPromises()

    expect(api.executeArchive).toHaveBeenCalledWith(
      [
        expect.objectContaining({
          children: [
            expect.objectContaining({ name: '01.mp4' }),
            expect.objectContaining({ name: '02.mp4' }),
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
      [expect.objectContaining({ children: [expect.objectContaining({ author_id: 1 })] })],
      'incremental',
    )
  })
})
