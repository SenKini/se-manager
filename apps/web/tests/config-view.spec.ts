import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as configApi from '@/features/config/api'
import * as dictionaryApi from '@/features/dictionary/api'
import ConfigListView from '@/features/config/pages/ConfigListView.vue'
import type { DirConfig } from '@/features/config/types'
import type { DictNode } from '@/features/dictionary/types'
import { dictNode } from './support/fixtures'

vi.mock('@/features/config/api', () => ({
  listConfigs: vi.fn(),
  fetchConfigStats: vi.fn(),
  getConfig: vi.fn(),
  createConfig: vi.fn(),
  updateConfig: vi.fn(),
  deleteConfigs: vi.fn(),
  setMainConfig: vi.fn(),
  inspectDir: vi.fn(),
  ensureDir: vi.fn(),
}))

vi.mock('@/features/dictionary/api', () => ({ listOptions: vi.fn() }))

const configMock = vi.mocked(configApi)
const dictionaryMock = vi.mocked(dictionaryApi)

function typeNode(overrides: Partial<DictNode> = {}): DictNode {
  return dictNode({
    id: 401,
    parent_id: 4,
    value: 'archive',
    label: '归档',
    depth: 2,
    ...overrides,
  })
}

function config(overrides: Partial<DirConfig> = {}): DirConfig {
  return {
    id: 1,
    path: 'D:\\archive',
    type_id: 401,
    type_label: '归档',
    is_main: false,
    ...overrides,
  }
}

const routes: RouteRecordRaw[] = [{ path: '/configs', name: 'configs', component: ConfigListView }]

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/configs')
  await router.isReady()
  const wrapper = mount(ConfigListView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.clearAllMocks()
  dictionaryMock.listOptions.mockResolvedValue([typeNode()])
  configMock.fetchConfigStats.mockResolvedValue([
    { type_id: 401, type_label: '归档', total: 1, main_total: 0 },
  ])
  configMock.listConfigs.mockResolvedValue({
    items: [config(), config({ id: 2, path: 'D:\\backup', is_main: true })],
    total: 2,
    page: 1,
    size: 20,
  })
})

describe('ConfigListView', () => {
  it('渲染路径、目录类型与主目录标记', async () => {
    const wrapper = await mountPage()
    const text = wrapper.text()
    expect(text).toContain('D:\\archive')
    expect(text).toContain('归档 1')
    expect(wrapper.findAll('.el-tag').some((tag) => tag.text() === '主目录')).toBe(true)
  })

  it('点「设为主目录」调用接口并刷新', async () => {
    configMock.setMainConfig.mockResolvedValue(config({ is_main: true }))
    const wrapper = await mountPage()
    const promote = wrapper.findAll('button').find((btn) => btn.text() === '设为主目录')
    expect(promote).toBeTruthy()
    await promote!.trigger('click')
    await flushPromises()
    expect(configMock.setMainConfig).toHaveBeenCalledWith(1)
    expect(configMock.listConfigs).toHaveBeenCalledTimes(2)
  })
})
