import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/lib/apiError'
import { triggerDownload } from '@/api/download'
import * as impexpApi from '@/features/impexp/api'
import ImportView from '@/features/impexp/pages/ImportView.vue'
import type { ImportReport } from '@/features/impexp/types'

vi.mock('@/api/download', () => ({
  triggerDownload: vi.fn(),
  queryString: vi.fn(() => ''),
}))

vi.mock('@/api/files', () => ({
  fileToBase64: vi.fn(async () => 'QkFTRTY0'),
  pickFile: vi.fn(),
  pickDirectory: vi.fn(),
}))

vi.mock('@/features/impexp/api', () => ({
  KIND_OPTIONS: [
    { value: 'resource', label: '资源' },
    { value: 'download', label: '下载记录' },
    { value: 'author', label: '作者' },
  ],
  formatSize: (bytes: number) => bytes + ' B',
  backupFromError: (cause: unknown) => {
    const details = (cause as { details?: { backup?: string | null } } | null)?.details
    return details?.backup ?? null
  },
  runPreflight: vi.fn(),
  runImport: vi.fn(),
  downloadErrorSheet: vi.fn(async () => undefined),
  templatePath: (kind: string) => '/impexp/template?kind=' + kind,
}))

const api = vi.mocked(impexpApi)
const download = vi.mocked(triggerDownload)

const routes: RouteRecordRaw[] = [
  { path: '/import', name: 'import', component: ImportView },
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
]

async function mountView() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/import')
  await router.isReady()
  const wrapper = mount(ImportView, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return wrapper
}

async function chooseFile(wrapper: Awaited<ReturnType<typeof mountView>>) {
  const input = wrapper.find('[data-test="file"]')
  const file = new File(['x'], 'resources.xlsx', {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  })
  Object.defineProperty(input.element, 'files', { value: [file] })
  await input.trigger('change')
  await flushPromises()
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
})

describe('ImportView 模板', () => {
  it('下载模板使用当前导入对象的模板路径', async () => {
    const wrapper = await mountView()
    const button = wrapper.findAll('button').find((item) => item.text() === '下载模板')
    expect(button).toBeTruthy()
    await button?.trigger('click')
    expect(download).toHaveBeenCalledWith('/impexp/template?kind=resource')
  })

  it('两种模式都提示留空字段会被清空', async () => {
    const wrapper = await mountView()
    expect(wrapper.text()).toContain('留空字段会被清空')
  })
})

describe('ImportView 预检失败', () => {
  it('预检失败时列出无法导入的行且禁用导入', async () => {
    api.runPreflight.mockResolvedValue({
      kind: 'resource',
      mode: 'incremental',
      total: 3,
      valid: 2,
      errors: [{ row: 3, message: '标题不能为空' }],
    })
    const wrapper = await mountView()
    await chooseFile(wrapper)
    await wrapper.find('[data-test="preflight"]').trigger('click')
    await flushPromises()

    expect(api.runPreflight).toHaveBeenCalledWith('resource', 'incremental', 'QkFTRTY0')
    expect(wrapper.text()).toContain('第 3 行')
    expect(wrapper.text()).toContain('标题不能为空')
    expect(wrapper.find('[data-test="start-import"]').attributes('disabled')).toBeDefined()
  })
})

describe('ImportView 错误表格导出与拖回', () => {
  it('预检失败时导出带行错误信息的 xlsx', async () => {
    api.runPreflight.mockResolvedValue({
      kind: 'resource',
      mode: 'incremental',
      total: 3,
      valid: 2,
      errors: [{ row: 3, message: '标题不能为空' }],
    })
    const wrapper = await mountView()
    await chooseFile(wrapper)
    await wrapper.find('[data-test="preflight"]').trigger('click')
    await flushPromises()

    await wrapper.find('[data-test="export-errors"]').trigger('click')
    await flushPromises()

    expect(impexpApi.downloadErrorSheet).toHaveBeenCalledWith(
      'QkFTRTY0',
      [{ row: 3, message: '标题不能为空' }],
      'import_errors.xlsx',
    )
  })

  it('导入失败时也能导出错误信息', async () => {
    api.runPreflight.mockResolvedValue(report())
    api.runImport.mockRejectedValue(new Error('写入失败：注入的失败'))
    const wrapper = await mountView()
    await chooseFile(wrapper)
    await preflightThenImport(wrapper)

    await wrapper.find('[data-test="export-errors"]').trigger('click')
    await flushPromises()

    const call = vi.mocked(impexpApi.downloadErrorSheet).mock.calls.at(-1)
    expect(call?.[0]).toBe('QkFTRTY0')
    expect(call?.[1]).toEqual([{ row: null, message: '写入失败：注入的失败' }])
  })

  it('把修正后的文件直接拖入本页等价于重新选文件', async () => {
    const wrapper = await mountView()
    const file = new File(['x'], 'fixed.xlsx')

    await wrapper.get('[data-test="drop-zone"]').trigger('drop', {
      dataTransfer: { files: [file] },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('fixed.xlsx')
    expect(wrapper.find('[data-test="preflight"]').attributes('disabled')).toBeUndefined()
  })
})

function report(overrides: Partial<ImportReport> = {}): ImportReport {
  return { kind: 'resource', mode: 'incremental', total: 1, valid: 1, errors: [], ...overrides }
}

async function preflightThenImport(wrapper: Awaited<ReturnType<typeof mountView>>) {
  await wrapper.find('[data-test="preflight"]').trigger('click')
  await flushPromises()
  await wrapper.find('[data-test="start-import"]').trigger('click')
  await flushPromises()
}

describe('ImportView 导入', () => {
  it('预检通过后执行导入并展示结果', async () => {
    api.runPreflight.mockResolvedValue(report())
    api.runImport.mockResolvedValue({
      ...report(),
      created: 1,
      updated: 1,
      deleted: 0,
      backup: null,
    })
    const wrapper = await mountView()
    await chooseFile(wrapper)
    await wrapper.find('[data-test="preflight"]').trigger('click')
    await flushPromises()
    expect(wrapper.find('[data-test="start-import"]').attributes('disabled')).toBeUndefined()

    await wrapper.find('[data-test="start-import"]').trigger('click')
    await flushPromises()

    expect(api.runImport).toHaveBeenCalledWith('resource', 'incremental', 'QkFTRTY0')
    expect(document.body.textContent).toContain('导入完成')
    expect(document.body.textContent).toContain('查看资源列表')
  })

  it('写入失败时提示已生成备份并给出路径', async () => {
    api.runPreflight.mockResolvedValue(report({ mode: 'overwrite' }))
    api.runImport.mockRejectedValue(
      new ApiError(400, 'import_invalid', '写入失败：注入的写入失败', {
        backup: 'D:/bak/import_resource_1.db',
      }),
    )
    const wrapper = await mountView()
    await chooseFile(wrapper)
    await preflightThenImport(wrapper)

    expect(wrapper.text()).toContain('已生成备份')
    expect(wrapper.text()).toContain('D:/bak/import_resource_1.db')
  })
})
