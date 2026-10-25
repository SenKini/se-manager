import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import ArchiveEntryView from '@/features/archive/pages/ArchiveEntryView.vue'
import ArchiveReviewView from '@/features/archive/pages/ArchiveReviewView.vue'
import type { ArchiveBatchItem, Preflight } from '@/features/archive/types'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import * as fieldApi from '@/features/field/api'
import ArchiveReviewTable from '@/features/archive/components/ArchiveReviewTable.vue'
import { dictNode, resourceTypeNode } from './support/fixtures'

vi.mock('@/features/archive/api', () => ({
  fetchPreflight: vi.fn(),
  listArchiveDownloads: vi.fn(),
  listArchiveSubdirs: vi.fn(),
  scanScope: vi.fn(),
  previewCodes: vi.fn(),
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
const authorMock = vi.mocked(authorApi)
const dictMock = vi.mocked(dictionaryApi)

const preflight: Preflight = {
  archive_dir: { id: 1, path: 'D:/arc', type_id: 401, type_label: '归档' },
  data_dir: { id: 2, path: 'D:/media', type_id: 402, type_label: '资源' },
  archivable_downloads: 1,
  archive_subdirs: 1,
  blocked_reason: null,
}

const batchItem: ArchiveBatchItem = {
  key: 'download-1',
  download_id: 1,
  display_path: 'D:/arc/Comic.zip',
  title: 'Comic',
  type_id: 201,
  date: '2026-01-31',
  size_bytes: 1024,
  modified_at: '',
  child_options: [],
  children: [],
}

const routes: RouteRecordRaw[] = [
  { path: '/archive', name: 'archive', component: ArchiveEntryView },
  { path: '/archive/review', name: 'archive-review', component: { template: '<div />' } },
  { path: '/archive/scan', name: 'archive-scan', component: { template: '<div />' } },
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
]

async function mountWith(component: unknown, path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(component as never, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return { wrapper, router }
}

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  api.fetchPreflight.mockResolvedValue(preflight)
  api.listArchiveDownloads.mockResolvedValue({
    items: [
      {
        id: 1,
        url: 'https://example.com/comic',
        author: '某某',
        type_id: 201,
        date: '2026-01-31',
        path: 'D:/arc/Comic.zip',
        type_label: '漫画',
      },
    ],
    total: 1,
  })
  api.previewCodes.mockResolvedValue({ codes: ['COMIC_000001'], children: [[]] })
  api.executeArchive.mockResolvedValue({
    source: 'download',
    succeeded: 1,
    failed: 0,
    items: [
      {
        resource_id: 9,
        code: 'COMIC_000001',
        title: 'Comic',
        file_path: 'D:/media/COMIC_000001.zip',
        children: [],
      },
    ],
    errors: [],
  })
  dictMock.listOptions.mockResolvedValue([resourceTypeNode()])
  const anime = resourceTypeNode({ id: 203, key: 'ANIME', value: 'anime', label: '动画' })
  const episode = resourceTypeNode({
    id: 606,
    parent_id: 203,
    key: 'episode',
    value: 'episode',
    label: '剧集',
    depth: 3,
  })
  anime.children = [episode]
  const root = dictNode({ id: 2, label: '资源类型' })
  root.children = [resourceTypeNode(), anime]
  dictMock.fetchTree.mockResolvedValue({ count: 1, roots: [root] })
  authorMock.listAuthorOptions.mockResolvedValue([{ id: 1, name: '某某' }])
})

function saveBatch(item: ArchiveBatchItem) {
  sessionStorage.setItem(
    'se-manager:archive-batch',
    JSON.stringify({ source: 'download', items: [item] }),
  )
}

function childBatch(): ArchiveBatchItem {
  return {
    ...batchItem,
    type_id: 203,
    children: [{ name: '01.mp4', title: '第一集' }],
    child_options: [{ name: '01.mp4', path: 'D:/arc/Comic/01.mp4', is_dir: false, size_bytes: 1 }],
  }
}

describe('ArchiveEntryView', () => {
  it('展示预检信息并可携清单进入确认页', async () => {
    const { wrapper, router } = await mountWith(ArchiveEntryView, '/archive')
    expect(wrapper.text()).toContain('D:/arc')
    expect(wrapper.text()).toContain('https://example.com/comic')
    await wrapper.find('[data-test="start-download"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('archive-review')
    const saved = sessionStorage.getItem('se-manager:archive-batch')
    expect(saved).toContain('download-1')
  })
})

describe('ArchiveReviewView', () => {
  it('预览编号并在归档时提交清单', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    expect(wrapper.text()).toContain('COMIC_000001')
    expect(wrapper.text()).toContain('Comic')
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
    expect(wrapper.text()).toContain('已选 1 项')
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

describe('ArchiveReviewView overwrite mode', () => {
  it('覆盖模式要求每条都指定作者', async () => {
    saveBatch(batchItem)
    const { wrapper } = await mountWith(ArchiveReviewView, '/archive/review')
    const inputs = wrapper.findAll('.el-radio-button input')
    expect(inputs.length).toBeGreaterThan(1)
    await inputs[1]?.setValue(true)
    await flushPromises()
    await wrapper.find('[data-test="execute-archive"]').trigger('click')
    await flushPromises()
    expect(api.executeArchive).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('覆盖归档要求每条都选择作者')
  })
})
