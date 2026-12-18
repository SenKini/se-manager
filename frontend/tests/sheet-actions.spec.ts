import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { nextTick } from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/api/client'
import { triggerDownload } from '@/api/download'
import * as impexpApi from '@/features/impexp/api'
import SheetActions from '@/features/impexp/components/SheetActions.vue'
import type { ImportReport } from '@/features/impexp/types'

vi.mock('@/api/download', () => ({
  triggerDownload: vi.fn(),
  queryString: (params: Record<string, string | number | null | undefined>) => {
    const search = new URLSearchParams()
    for (const [key, value] of Object.entries(params)) {
      if (value === undefined || value === null || value === '') continue
      search.set(key, String(value))
    }
    const text = search.toString()
    return text ? '?' + text : ''
  },
}))

vi.mock('@/api/files', () => ({
  fileToBase64: vi.fn(async () => 'QkFTRTY0'),
  pickFile: vi.fn(),
  pickDirectory: vi.fn(),
}))

vi.mock('@/features/impexp/api', () => ({
  formatSize: (bytes: number) => bytes + ' B',
  backupFromError: (cause: unknown) => {
    const details = (cause as { details?: { backup?: string | null } } | null)?.details
    return details?.backup ?? null
  },
  runPreflight: vi.fn(),
  runImport: vi.fn(),
  templatePath: (kind: string) => '/impexp/template?kind=' + kind,
  exportPath: (kind: string, filters: Record<string, unknown> = {}) => {
    const search = new URLSearchParams()
    for (const [key, value] of Object.entries(filters)) {
      if (value === undefined || value === null || value === '') continue
      search.set(key, String(value))
    }
    const text = search.toString()
    return '/impexp/export?kind=' + kind + (text ? '&' + text : '')
  },
}))

const api = vi.mocked(impexpApi)
const download = vi.mocked(triggerDownload)

type Page = ReturnType<typeof mountActions>

function mountActions(props: { exportDisabled?: boolean } = {}) {
  return mount(SheetActions, {
    props: {
      kind: 'resource',
      filters: { keyword: '海边的卡夫卡', author_id: 7, date_from: '2024-01-01' },
      ...props,
    },
    attachTo: document.body,
    global: { plugins: [ElementPlus] },
  })
}

async function command(wrapper: Page, name: 'template' | 'import' | 'export') {
  wrapper.findComponent({ name: 'ElDropdown' }).vm.$emit('command', name)
  await flushPromises()
}

function report(overrides: Partial<ImportReport> = {}): ImportReport {
  return { kind: 'resource', mode: 'incremental', total: 1, valid: 1, errors: [], ...overrides }
}

async function chooseFile() {
  const input = document.querySelector<HTMLInputElement>('[data-test="import-file"]')
  expect(input).toBeTruthy()
  const file = new File(['x'], 'resources.xlsx')
  Object.defineProperty(input, 'files', { value: [file], configurable: true })
  input!.dispatchEvent(new Event('change'))
  await flushPromises()
  await nextTick()
}

function click(test: string) {
  const element = document.querySelector<HTMLElement>(`[data-test="${test}"]`)
  expect(element).toBeTruthy()
  element!.click()
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
})

describe('SheetActions 下拉', () => {
  it('模板、导入、导出收在一个下拉按钮里', async () => {
    const wrapper = mountActions()

    const labels = wrapper.findAll('button').map((button) => button.text())
    expect(labels).toHaveLength(1)
    expect(labels[0]).toContain('清单')
  })

  it('下载模板走当前表格的模板接口', async () => {
    const wrapper = mountActions()
    await command(wrapper, 'template')

    expect(download).toHaveBeenCalledWith('/impexp/template?kind=resource')
  })

  it('导出带上当前筛选条件', async () => {
    const wrapper = mountActions()
    await command(wrapper, 'export')

    const [path] = download.mock.calls[0] ?? []
    expect(String(path)).toBe(
      '/impexp/export?kind=resource&keyword=%E6%B5%B7%E8%BE%B9%E7%9A%84%E5%8D%A1%E5%A4%AB%E5%8D%A1&author_id=7&date_from=2024-01-01',
    )
  })

  it('表格为空时导出项不可点', async () => {
    const wrapper = mountActions({ exportDisabled: true })
    await wrapper.find('[data-test="sheet-menu"]').trigger('click')
    await nextTick()
    await nextTick()

    const items = Array.from(document.querySelectorAll<HTMLElement>('.el-dropdown-menu__item'))
    const labels = items.map((item) => item.textContent?.trim() ?? '')
    expect(labels).toEqual(['下载模板', '导入清单', '导出清单'])
    expect(items[2]?.classList.contains('is-disabled')).toBe(true)
    expect(items[0]?.classList.contains('is-disabled')).toBe(false)
  })
})

describe('SheetActions 导入', () => {
  it('预检失败时列出无法导入的行且禁用导入', async () => {
    api.runPreflight.mockResolvedValue(
      report({ total: 3, valid: 2, errors: [{ row: 3, message: '标题不能为空' }] }),
    )
    const wrapper = mountActions()
    await command(wrapper, 'import')
    await chooseFile()
    click('import-preflight')
    await flushPromises()

    expect(api.runPreflight).toHaveBeenCalledWith('resource', 'incremental', 'QkFTRTY0')
    expect(document.body.textContent).toContain('第 3 行')
    expect(document.body.textContent).toContain('标题不能为空')
    const start = document.querySelector<HTMLButtonElement>('[data-test="import-start"]')
    expect(start?.disabled).toBe(true)
  })

  it('预检通过后导入、关掉弹窗并通知列表刷新', async () => {
    api.runPreflight.mockResolvedValue(report())
    api.runImport.mockResolvedValue({
      ...report(),
      created: 1,
      updated: 1,
      deleted: 0,
      backup: null,
    })
    const wrapper = mountActions()
    await command(wrapper, 'import')
    await chooseFile()
    click('import-preflight')
    await flushPromises()
    click('import-start')
    await flushPromises()

    expect(api.runImport).toHaveBeenCalledWith('resource', 'incremental', 'QkFTRTY0')
    expect(wrapper.emitted('imported')).toHaveLength(1)
    expect(document.body.textContent).toContain('导入完成')
  })

  it('写入失败时提示已生成备份并给出路径', async () => {
    api.runPreflight.mockResolvedValue(report({ mode: 'overwrite' }))
    api.runImport.mockRejectedValue(
      new ApiError(400, 'import_invalid', '写入失败', {
        backup: 'D:/bak/import_resource_1.db',
      }),
    )
    const wrapper = mountActions()
    await command(wrapper, 'import')
    await chooseFile()
    click('import-preflight')
    await flushPromises()
    click('import-start')
    await flushPromises()

    expect(document.body.textContent).toContain('已生成备份')
    expect(document.body.textContent).toContain('D:/bak/import_resource_1.db')
  })

  it('重新打开弹窗时清掉上次的文件与预检结果', async () => {
    api.runPreflight.mockResolvedValue(report())
    const wrapper = mountActions()
    await command(wrapper, 'import')
    await chooseFile()
    click('import-preflight')
    await flushPromises()
    expect(document.body.textContent).toContain('resources.xlsx')

    const cancel = Array.from(document.querySelectorAll('button')).find(
      (button) => button.textContent?.trim() === '取消',
    )
    cancel!.click()
    await flushPromises()
    await command(wrapper, 'import')

    expect(document.body.textContent).not.toContain('resources.xlsx')
    expect(document.querySelector('.report')).toBeNull()
  })
})
