import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as archiveApi from '@/features/archive/api'
import ArchiveScanView from '@/features/archive/pages/ArchiveScanView.vue'
import type { ArchiveSubdirListing, ScanScope } from '@/features/archive/types'

vi.mock('@/features/archive/api', () => ({
  listArchiveSubdirs: vi.fn(),
  scanScope: vi.fn(),
}))

const api = vi.mocked(archiveApi)

const root = 'D:/arc'
const seasonPath = root + '/2025冬番'
const volumePath = seasonPath + '/第1卷'

const rootListing: ArchiveSubdirListing = {
  root,
  path: root,
  items: [
    {
      name: '2025冬番',
      path: seasonPath,
      entry_count: 2,
      has_subdirs: true,
    },
  ],
}

const seasonListing: ArchiveSubdirListing = {
  root,
  path: seasonPath,
  items: [
    {
      name: '第1卷',
      path: volumePath,
      entry_count: 1,
      has_subdirs: false,
    },
  ],
}

const scope: ScanScope = {
  root,
  scope: seasonPath,
  items: [
    {
      name: '某动画',
      path: seasonPath + '/某动画',
      is_dir: true,
      size_bytes: 0,
      modified_at: '2026-01-31 10:00:00',
      children: [],
    },
  ],
  total: 1,
}

const volumeScope: ScanScope = {
  root,
  scope: volumePath,
  items: [
    {
      name: '01.mp4',
      path: volumePath + '/01.mp4',
      is_dir: false,
      size_bytes: 1024,
      modified_at: '2026-01-31 10:00:00',
      children: [],
    },
  ],
  total: 1,
}

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((done) => {
    resolve = done
  })
  return { promise, resolve }
}

const routes: RouteRecordRaw[] = [
  { path: '/archive', name: 'archive', component: { template: '<div />' } },
  { path: '/archive/review', name: 'archive-review', component: { template: '<div />' } },
  { path: '/archive/scan', name: 'archive-scan', component: ArchiveScanView },
]

async function mountView() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/archive/scan')
  await router.isReady()
  const wrapper = mount(ArchiveScanView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  api.listArchiveSubdirs.mockImplementation((path?: string) =>
    Promise.resolve(path === seasonPath ? seasonListing : rootListing),
  )
  api.scanScope.mockResolvedValue(scope)
})

describe('ArchiveScanView', () => {
  it('首次加载目录树并默认扫描第一个子目录', async () => {
    const wrapper = await mountView()

    expect(api.listArchiveSubdirs).toHaveBeenCalledWith(undefined)
    expect(api.scanScope).toHaveBeenCalledWith(seasonPath)
    expect(wrapper.text()).toContain('某动画')
  })

  it('展开目录时懒加载下一层并允许扫描更深子目录', async () => {
    const wrapper = await mountView()

    await wrapper.find('.el-tree-node__expand-icon').trigger('click')
    await flushPromises()

    expect(api.listArchiveSubdirs).toHaveBeenCalledWith(seasonPath)
    expect(wrapper.text()).toContain('第1卷')

    const volume = wrapper
      .findAll('.el-tree-node__content')
      .find((node) => node.text().includes('第1卷'))
    expect(volume).toBeTruthy()
    await volume!.trigger('click')
    await flushPromises()

    expect(api.scanScope).toHaveBeenLastCalledWith(volumePath)
  })
})

it('切换扫描范围时立即清空旧条目并禁用下一步', async () => {
  const wrapper = await mountView()
  const pending = deferred<ScanScope>()
  api.scanScope.mockReturnValueOnce(pending.promise)

  await wrapper.find('.el-tree-node__expand-icon').trigger('click')
  await flushPromises()
  const volume = wrapper
    .findAll('.el-tree-node__content')
    .find((node) => node.text().includes('第1卷'))
  await volume!.trigger('click')

  expect(wrapper.text()).not.toContain('某动画')
  expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeDefined()

  pending.resolve(volumeScope)
  await flushPromises()

  expect(wrapper.text()).toContain('01.mp4')
  expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeUndefined()
})

it('过期的扫描结果不会覆盖后选中的范围', async () => {
  const wrapper = await mountView()
  const late = deferred<ScanScope>()
  api.scanScope.mockImplementation((path: string) =>
    path === volumePath ? late.promise : Promise.resolve(scope),
  )

  await wrapper.find('.el-tree-node__expand-icon').trigger('click')
  await flushPromises()
  const volume = wrapper
    .findAll('.el-tree-node__content')
    .find((node) => node.text().includes('第1卷'))
  await volume!.trigger('click')
  const season = wrapper
    .findAll('.el-tree-node__content')
    .find((node) => node.text().includes('2025冬番'))
  await season!.trigger('click')
  await flushPromises()

  expect(wrapper.text()).toContain('某动画')
  late.resolve(volumeScope)
  await flushPromises()

  expect(wrapper.text()).toContain('某动画')
  expect(wrapper.text()).not.toContain('01.mp4')
})

it('子目录加载失败后仍可再次展开重试', async () => {
  const wrapper = await mountView()
  api.listArchiveSubdirs.mockRejectedValueOnce(new Error('目录被占用'))

  await wrapper.find('.el-tree-node__expand-icon').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('目录被占用')
  const failedCalls = api.listArchiveSubdirs.mock.calls.length

  await wrapper.find('.el-tree-node__expand-icon').trigger('click')
  await flushPromises()

  expect(api.listArchiveSubdirs.mock.calls.length).toBeGreaterThan(failedCalls)
  expect(wrapper.text()).toContain('第1卷')
})

it('归档主目录没有子目录时显示空态且不发起扫描', async () => {
  api.listArchiveSubdirs.mockResolvedValue({ root, path: root, items: [] })

  const wrapper = await mountView()

  expect(wrapper.text()).toContain('归档主目录下还没有子目录')
  expect(api.scanScope).not.toHaveBeenCalled()
  expect(wrapper.find('[data-test="next-review"]').attributes('disabled')).toBeDefined()
})
