import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it, vi } from 'vitest'

import ReconcileRunView from '@/features/reconcile/pages/ReconcileRunView.vue'
import { messages, stubClipboard } from './support/clipboard'
import { makeRunRouter, mountResult, page, selectKind, summary } from './support/reconcileFixtures'

const { startJob, fetchJob, cancelJob, fetchDifferences } = vi.hoisted(() => ({
  startJob: vi.fn(),
  fetchJob: vi.fn(),
  cancelJob: vi.fn(),
  fetchDifferences: vi.fn(),
}))

vi.mock('@/features/reconcile/api', () => ({ startJob, fetchJob, cancelJob, fetchDifferences }))
vi.mock('@/features/dictionary/api', () => ({
  listOptions: vi.fn(async () => [
    { id: 201, parent_id: 2, key: 'COMIC', value: null, label: '漫画', depth: 2, builtin: true },
  ]),
}))

describe('ReconcileRunView', () => {
  it('starts a job and shows finished counts', async () => {
    startJob.mockResolvedValue(summary({ status: 'running', total_diffs: 0 }))
    fetchJob.mockResolvedValue(summary())
    const router = await makeRunRouter()
    const wrapper = mount(ReconcileRunView, { global: { plugins: [router, ElementPlus] } })
    await flushPromises()

    const button = wrapper.findAll('button').find((item) => item.text().includes('开始检查'))
    expect(button).toBeTruthy()
    await button?.trigger('click')
    await flushPromises()

    expect(startJob).toHaveBeenCalledWith({ dir_type_id: 402, type_ids: [] })
    expect(wrapper.text()).toContain('检查完成')
    expect(wrapper.text()).toContain('文件缺失')
    expect(wrapper.text()).toContain('查看差异明细')
  })
})

describe('ReconcileResultView', () => {
  it('renders differences and switches categories', async () => {
    fetchJob.mockResolvedValue(summary())
    fetchDifferences.mockResolvedValue(
      page([
        {
          kind: 'file_missing',
          code: 'COMIC_000001',
          title: '海边的异邦人',
          path: 'D:/media/gone',
          reason: '目录不存在',
        },
      ]),
    )
    const wrapper = await mountResult()

    expect(fetchDifferences).toHaveBeenCalledWith('job-1', 'file_missing', 0, 100)
    expect(wrapper.text()).toContain('COMIC_000001')
    expect(wrapper.text()).toContain('目录不存在')
    expect(wrapper.text()).toContain('全部（2）')

    expect(wrapper.findAll('button').some((item) => item.text().includes('上一类'))).toBe(false)
    expect(wrapper.findAll('button').some((item) => item.text().includes('下一类'))).toBe(false)

    await selectKind(wrapper, '未登记文件')
    expect(fetchDifferences).toHaveBeenLastCalledWith('job-1', 'unregistered_file', 0, 100)
  })

  it('复制按钮的名字跟着当前分类变（R-028）', async () => {
    fetchJob.mockResolvedValue(summary())
    fetchDifferences.mockResolvedValue(page([]))
    const wrapper = await mountResult()

    expect(wrapper.get('[data-test="copy-paths"]').text()).toContain('文件缺失')

    await selectKind(wrapper, '未登记文件')

    expect(wrapper.get('[data-test="copy-paths"]').text()).toContain('未登记文件')
  })
})

describe('ReconcileResultView 复制范围', () => {
  it('复制的是当前分类的全部路径，不是当前页 100 条（R-028 / Q-20）', async () => {
    fetchJob.mockResolvedValue(summary())
    fetchDifferences.mockResolvedValue(
      page([{ kind: 'file_missing', code: null, title: null, path: 'D:/a', reason: '' }], {
        kind: 'file_missing',
        kind_label: '文件缺失',
        total: 1200,
      }),
    )
    const restore = stubClipboard(() => Promise.resolve())
    const wrapper = await mountResult()

    await wrapper.get('[data-test="copy-paths"]').trigger('click')
    await flushPromises()

    expect(fetchDifferences).toHaveBeenLastCalledWith('job-1', 'file_missing', 1000, 500)
    expect(messages().some((text) => text.includes('已复制 3 条'))).toBe(true)
    restore()
  })

  it('剪贴板不可用时给中文提示，不把英文 DOMException 上屏', async () => {
    fetchJob.mockResolvedValue(summary())
    fetchDifferences.mockResolvedValue(
      page([{ kind: 'file_missing', code: null, title: null, path: 'D:/a', reason: '' }]),
    )
    const restore = stubClipboard(() =>
      Promise.reject(new DOMException("Failed to execute 'writeText' on 'Clipboard'")),
    )
    const wrapper = await mountResult()

    await wrapper.get('[data-test="copy-paths"]').trigger('click')
    await flushPromises()

    expect(messages().some((text) => text.includes('复制失败'))).toBe(true)
    expect(messages().some((text) => text.includes('writeText'))).toBe(false)
    // 失败只走消息提示，不再塞进页面的 error alert
    expect(wrapper.find('.el-alert').exists()).toBe(false)
    restore()
  })
})

describe('ReconcileResultView 适用范围', () => {
  it('归档目录扫描时结果页说明未登记文件属预期（R-029）', async () => {
    fetchJob.mockResolvedValue(
      summary({ scope: { ...summary().scope, dir_type_id: 401, dir_type_label: '归档' } }),
    )
    fetchDifferences.mockResolvedValue(page([]))
    const wrapper = await mountResult()

    expect(wrapper.text()).toContain('属预期')
    expect(wrapper.text()).toContain('未登记文件')
  })
})
