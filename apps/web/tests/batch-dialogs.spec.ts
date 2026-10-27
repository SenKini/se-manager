import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { nextTick, type Component } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import ArchiveBatchDialog from '@/features/archive/components/ArchiveBatchDialog.vue'
import AuthorBatchDialog from '@/features/author/components/AuthorBatchDialog.vue'
import ResourceBatchDialog from '@/features/resource/components/ResourceBatchDialog.vue'
import * as authorApi from '@/features/author/api'
import * as resourceApi from '@/features/resource/api'
import type { DictNode } from '@/features/dictionary/types'
import { RESOURCE_TYPES } from './support/fixtures'

vi.mock('@/features/resource/api', () => ({ batchUpdateResources: vi.fn() }))
vi.mock('@/features/author/api', () => ({ batchUpdateAuthors: vi.fn() }))

const resourceMock = vi.mocked(resourceApi)
const authorMock = vi.mocked(authorApi)

const types: DictNode[] = RESOURCE_TYPES
const statuses: DictNode[] = [
  {
    id: 601,
    parent_id: 6,
    key: 'full',
    value: 'full',
    label: '完全',
    depth: 2,
    builtin: true,
    children: [],
  },
]

let wrapper: VueWrapper | null = null

async function mountDialog(component: Component, props: Record<string, unknown>) {
  wrapper = mount(component, {
    props: props as never,
    global: { plugins: [ElementPlus] },
    attachTo: document.body,
  })
  await flushPromises()
  return wrapper
}

async function chooseOption(selectIndex: number, label: string) {
  const selects = document.querySelectorAll('.el-select__wrapper')
  const target = selects[selectIndex]
  if (!(target instanceof HTMLElement)) throw new Error('select not found: ' + selectIndex)
  target.click()
  await nextTick()
  await new Promise((resolve) => setTimeout(resolve, 60))
  const options = Array.from(document.querySelectorAll('.el-select-dropdown__item'))
  const option = options.find((item) => item.textContent?.includes(label))
  if (!(option instanceof HTMLElement)) throw new Error('option not found: ' + label)
  option.click()
  await nextTick()
  await flushPromises()
}

beforeEach(() => {
  vi.clearAllMocks()
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  document.body.innerHTML = ''
})

describe('ResourceBatchDialog', () => {
  it('把选中的类型提交给批量接口', async () => {
    resourceMock.batchUpdateResources.mockResolvedValue({ updated: [1, 2], skipped: [] })
    const mounted = await mountDialog(ResourceBatchDialog, {
      visible: true,
      ids: [1, 2],
      typeOptions: types,
      authorOptions: [],
      correctionOptions: [],
    })
    await chooseOption(0, '动画')
    await mounted.find('[data-test="batch-fill-save"]').trigger('click')
    await flushPromises()
    expect(resourceMock.batchUpdateResources).toHaveBeenCalledWith([1, 2], { type_id: 203 })
    expect(mounted.emitted('applied')?.[0]).toEqual([2])
  })

  it('勾「清空该项」时提交空串，没填的字段不出现', async () => {
    resourceMock.batchUpdateResources.mockResolvedValue({ updated: [1], skipped: [] })
    const mounted = await mountDialog(ResourceBatchDialog, {
      visible: true,
      ids: [1],
      typeOptions: types,
      authorOptions: [],
      correctionOptions: [],
    })
    await mounted.find('[data-test="clear-alias"] input').setValue(true)
    await mounted.find('[data-test="batch-fill-save"]').trigger('click')
    await flushPromises()

    expect(resourceMock.batchUpdateResources).toHaveBeenCalledWith([1], { alias: '' })
  })

  it('没有填写任何字段时提示并拒绝提交', async () => {
    const mounted = await mountDialog(ResourceBatchDialog, {
      visible: true,
      ids: [1],
      typeOptions: types,
      authorOptions: [],
      correctionOptions: [],
    })
    await mounted.find('[data-test="batch-fill-save"]').trigger('click')
    await flushPromises()
    expect(resourceMock.batchUpdateResources).not.toHaveBeenCalled()
    expect(mounted.text()).toContain('请至少选择一个要填写的字段')
  })
})

describe('AuthorBatchDialog', () => {
  it('把选中的收藏状态提交给批量接口', async () => {
    authorMock.batchUpdateAuthors.mockResolvedValue({ updated: [3], skipped: [] })
    const mounted = await mountDialog(AuthorBatchDialog, {
      visible: true,
      ids: [3],
      types,
      statuses,
    })
    await chooseOption(0, '完全')
    await mounted.find('[data-test="author-batch-save"]').trigger('click')
    await flushPromises()
    expect(authorMock.batchUpdateAuthors).toHaveBeenCalledWith([3], { favorite_status_id: 601 })
  })
})

describe('ArchiveBatchDialog', () => {
  it('把填写的备注应用到选中条目', async () => {
    const mounted = await mountDialog(ArchiveBatchDialog, {
      visible: true,
      count: 2,
      typeOptions: [],
      authorOptions: [],
      correctionOptions: [],
    })
    const textarea = mounted.find('textarea')
    await textarea.setValue('统一备注')
    await mounted.find('[data-test="archive-batch-apply"]').trigger('click')
    await flushPromises()
    expect(mounted.emitted('apply')?.[0]).toEqual([{ remark: '统一备注' }])
  })
})
