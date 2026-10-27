import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import ReconcileResultView from '@/features/reconcile/pages/ReconcileResultView.vue'
import ReconcileRunView from '@/features/reconcile/pages/ReconcileRunView.vue'
import type { DiffPage, ReconcileSummary } from '@/features/reconcile/types'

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

function summary(overrides: Partial<ReconcileSummary> = {}): ReconcileSummary {
  return {
    job_id: 'job-1',
    status: 'done',
    scope: {
      dir_type_id: 402,
      type_ids: [201],
      all_types: false,
      dir_type_label: '资源',
      type_labels: [{ id: 201, label: '漫画' }],
      root: 'D:/media',
    },
    started_at: '2026-10-25 10:00:00',
    finished_at: '2026-10-25 10:00:05',
    elapsed_seconds: 5,
    scanned: 12,
    total: 12,
    current: null,
    counts: {
      file_missing: 1,
      unregistered_file: 1,
      duplicate_code: 0,
      sequence_anomaly: 0,
      orphan_extra: 0,
    },
    total_diffs: 2,
    skipped_dirs: [],
    error: null,
    ...overrides,
  }
}

function page(items: DiffPage['items']): DiffPage {
  return { kind: 'all', kind_label: '全部差异', items, total: items.length, offset: 0, limit: 100 }
}

async function makeRouter(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/reconcile',
        name: 'reconcile',
        component: { template: '<div />' },
      },
      {
        path: '/reconcile/result',
        name: 'reconcile-result',
        component: { template: '<div />' },
      },
      { path: '/resources', name: 'resources', component: { template: '<div />' } },
      {
        path: '/:pathMatch(.*)*',
        component: { template: '<div />' },
      },
    ],
  })
  await router.push(path)
  return router
}

describe('ReconcileRunView', () => {
  it('starts a job and shows finished counts', async () => {
    startJob.mockResolvedValue(summary({ status: 'running', total_diffs: 0 }))
    fetchJob.mockResolvedValue(summary())
    const router = await makeRouter('/reconcile')
    const wrapper = mount(ReconcileRunView, {
      global: { plugins: [router, ElementPlus] },
    })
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
    const router = await makeRouter('/reconcile/result?job=job-1')
    const wrapper = mount(ReconcileResultView, {
      global: { plugins: [router, ElementPlus] },
      attachTo: document.body,
    })
    await flushPromises()

    expect(fetchDifferences).toHaveBeenCalledWith('job-1', 'file_missing', 0, 100)
    expect(wrapper.text()).toContain('COMIC_000001')
    expect(wrapper.text()).toContain('目录不存在')
    expect(wrapper.text()).toContain('全部（2）')

    expect(wrapper.findAll('button').some((item) => item.text().includes('上一类'))).toBe(false)
    expect(wrapper.findAll('button').some((item) => item.text().includes('下一类'))).toBe(false)

    const tab = wrapper
      .findAll('.el-radio-button')
      .find((item) => item.text().includes('未登记文件'))
    expect(tab).toBeTruthy()
    await tab?.find('input').setValue(true)
    await flushPromises()
    expect(fetchDifferences).toHaveBeenLastCalledWith('job-1', 'unregistered_file', 0, 100)
  })
})
