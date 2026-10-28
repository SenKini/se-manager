import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { expect, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import ArchiveEntryView from '@/features/archive/pages/ArchiveEntryView.vue'
import ArchiveResultDialog from '@/features/archive/components/ArchiveResultDialog.vue'
import type { ArchivableDownload, ArchiveBatchItem, Preflight } from '@/features/archive/types'
import * as authorApi from '@/features/author/api'
import * as dictionaryApi from '@/features/dictionary/api'
import { dictNode, resourceTypeNode } from './fixtures'

export const preflight: Preflight = {
  archive_dir: { id: 1, path: 'D:/arc', type_id: 401, type_label: '归档' },
  data_dir: { id: 2, path: 'D:/media', type_id: 402, type_label: '资源' },
  archivable_downloads: 1,
  archive_subdirs: 1,
  blocked_reason: null,
}

export const batchItem: ArchiveBatchItem = {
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

/**
 * 挂载归档页面并接上内存路由。
 * 目标路径的路由组件被替换成传入的页面，再套一层 `router-view` 渲染——
 * 这样页面是真正的路由组件，`onBeforeRouteLeave` 之类的守卫才会生效（R-021）。
 */
export async function mountWith(component: unknown, path: string) {
  const table = routes.map((route) =>
    route.path === path ? { ...route, component: component as never } : route,
  )
  const router = createRouter({ history: createMemoryHistory(), routes: table })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(
    { template: '<router-view />' },
    { global: { plugins: [router, ElementPlus] } },
  )
  await flushPromises()
  return { wrapper, router }
}

/** 确认清单默认不勾任何条目：执行前必须先「全选」（S3 语义）。 */
export async function selectAllRows(wrapper: Awaited<ReturnType<typeof mountWith>>['wrapper']) {
  await wrapper.find('[data-test="select-all-rows"]').trigger('click')
  await flushPromises()
}

/** 可归档下载记录：默认是单文件；目录型用 `directoryDownload()`。 */
export function downloadRecord(overrides: Partial<ArchivableDownload> = {}): ArchivableDownload {
  return {
    id: 1,
    url: 'https://example.com/comic',
    author: '某某',
    type_id: 201,
    date: '2026-01-31',
    path: 'D:/arc/Comic.zip',
    type_label: '漫画',
    is_dir: false,
    children: [],
    ...overrides,
  }
}

/** 已下载路径是目录的记录：带两个可直接勾选的二级条目（R-015 / R-036）。 */
export function directoryDownload(): ArchivableDownload {
  return downloadRecord({
    path: 'D:/arc/某动画',
    is_dir: true,
    children: [
      { name: '01.mp4', path: 'D:/arc/某动画/01.mp4', is_dir: false, size_bytes: 10 },
      { name: '02.mp4', path: 'D:/arc/某动画/02.mp4', is_dir: false, size_bytes: 20 },
    ],
  })
}

/** 归档相关接口的默认桩数据；调用方需先用 vi.mock 声明同名模块。 */
export function primeArchiveMocks(): void {
  const api = vi.mocked(archiveApi)
  api.fetchPreflight.mockResolvedValue(preflight)
  api.listArchiveDownloads.mockResolvedValue({ items: [downloadRecord()], total: 1 })
  api.previewCodes.mockResolvedValue({ codes: ['COMIC_000001'], children: [[]] })
  api.precheckArchive.mockResolvedValue({
    ok: true,
    issues: [],
    replace: { authors: ['某某'], resources: 2, children: 1, files: 3 },
  })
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
  const dictMock = vi.mocked(dictionaryApi)
  dictMock.listOptions.mockResolvedValue([resourceTypeNode()])
  dictMock.fetchTree.mockResolvedValue({ count: 1, roots: [typeTree()] })
  vi.mocked(authorApi).listAuthorOptions.mockResolvedValue([{ id: 1, name: '某某' }])
}

/** 资源类型树：一级三种 + 动画下的剧集。 */
function typeTree() {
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
  return root
}

export function saveBatch(item: ArchiveBatchItem): void {
  saveBatchItems([item])
}

export function saveBatchItems(items: ArchiveBatchItem[]): void {
  sessionStorage.setItem('se-manager:archive-batch', JSON.stringify({ source: 'download', items }))
}

export function childBatch(): ArchiveBatchItem {
  return {
    ...batchItem,
    type_id: 203,
    children: [{ name: '01.mp4', title: '第一集' }],
    child_options: [{ name: '01.mp4', path: 'D:/arc/Comic/01.mp4', is_dir: false, size_bytes: 1 }],
  }
}

export function failedBatchItem(overrides: Partial<ArchiveBatchItem> = {}): ArchiveBatchItem {
  return {
    ...batchItem,
    key: 'download-2',
    download_id: 2,
    title: 'Fail',
    display_path: 'D:/arc/Fail.zip',
    ...overrides,
  }
}

/** 归档执行桩：让给定下标的条目全部失败、其余都不算成功（`errors.index` 对应提交顺序）。 */
export function primeFailures(indices: number[]): void {
  vi.mocked(archiveApi).executeArchive.mockResolvedValue({
    source: 'download',
    succeeded: 0,
    failed: indices.length,
    items: [],
    errors: indices.map((index) => ({ index, title: `条目${index}`, reason: '源路径不存在' })),
  })
}

/** 归档执行桩：第一条成功、第二条失败（errors.index 对应提交顺序）。 */
export function primePartialFailure(): void {
  vi.mocked(archiveApi).executeArchive.mockResolvedValue({
    source: 'download',
    succeeded: 1,
    failed: 1,
    items: [
      {
        resource_id: 9,
        code: 'COMIC_000001',
        title: 'Comic',
        file_path: 'D:/media/COMIC_000001.zip',
        children: [],
      },
    ],
    errors: [{ index: 1, title: 'Fail', reason: '源路径不存在' }],
  })
}

/** 点击归档结果弹窗页脚的「关闭」按钮（不能取 findAll()[0]，那是头部关闭图标）。 */
export async function closeResult(
  wrapper: Awaited<ReturnType<typeof mountWith>>['wrapper'],
): Promise<void> {
  const dialog = wrapper.findComponent(ArchiveResultDialog)
  const close = dialog.findAll('button').find((button) => button.text() === '关闭')
  expect(close).toBeDefined()
  await close!.trigger('click')
  await flushPromises()
}
