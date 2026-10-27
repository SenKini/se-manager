import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus, { ElMessageBox } from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as configApi from '@/features/config/api'
import * as dictionaryApi from '@/features/dictionary/api'
import ConfigDialog from '@/features/config/components/ConfigDialog.vue'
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

describe('ConfigListView 单条删除', () => {
  it('点删除先弹确认，取消则不调删除接口', async () => {
    const confirm = vi.spyOn(ElMessageBox, 'confirm').mockRejectedValue(new Error('cancel'))
    const wrapper = await mountPage()
    const remove = wrapper.findAll('button').find((btn) => btn.text() === '删除')
    expect(remove).toBeTruthy()

    await remove!.trigger('click')
    await flushPromises()

    expect(confirm).toHaveBeenCalled()
    expect(configMock.deleteConfigs).not.toHaveBeenCalled()
    confirm.mockRestore()
  })
})

describe('ConfigDialog 路径是文件', () => {
  it('提示该路径不是目录，且不给「创建该目录」入口', async () => {
    configMock.inspectDir.mockResolvedValue({
      path: 'D:\\note.txt',
      absolute: true,
      exists: false,
      is_file: true,
      writable: false,
      creatable: false,
      reason: '该路径不是目录',
    })
    const wrapper = mount(ConfigDialog, {
      props: { visible: true, config: null, types: [typeNode()] },
      global: { plugins: [ElementPlus] },
      attachTo: document.body,
    })
    await flushPromises()
    const input = document.querySelector<HTMLInputElement>('[data-test="config-path"]')
    expect(input).not.toBeNull()
    input!.value = 'D:\\note.txt'
    input!.dispatchEvent(new Event('input'))
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()

    const text = document.body.textContent ?? ''
    expect(text).toContain('未通过 · 该路径不是目录')
    expect(text).not.toContain('创建该目录')
    expect(configMock.inspectDir).toHaveBeenCalledWith('D:\\note.txt')
    wrapper.unmount()
  })
})
