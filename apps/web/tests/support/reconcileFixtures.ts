import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { expect } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import ReconcileResultView from '@/features/reconcile/pages/ReconcileResultView.vue'
import type { DiffPage, ReconcileSummary } from '@/features/reconcile/types'

type Wrapper = ReturnType<typeof mount>

export function summary(overrides: Partial<ReconcileSummary> = {}): ReconcileSummary {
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

export function page(items: DiffPage['items'], overrides: Partial<DiffPage> = {}): DiffPage {
  return {
    kind: 'all',
    kind_label: '全部差异',
    items,
    total: items.length,
    offset: 0,
    limit: 100,
    ...overrides,
  }
}

async function makeRouter(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/reconcile', name: 'reconcile', component: { template: '<div />' } },
      { path: '/reconcile/result', name: 'reconcile-result', component: { template: '<div />' } },
      { path: '/resources', name: 'resources', component: { template: '<div />' } },
      { path: '/:pathMatch(.*)*', component: { template: '<div />' } },
    ],
  })
  await router.push(path)
  return router
}

/** 挂载结果页并等首屏数据到位（`onMounted` 里要先拉 summary 再拉条目）。 */
export async function mountResult(): Promise<Wrapper> {
  const router = await makeRouter('/reconcile/result?job=job-1')
  const wrapper = mount(ReconcileResultView, {
    global: { plugins: [router, ElementPlus] },
    attachTo: document.body,
  })
  await flushPromises()
  return wrapper
}

export async function makeRunRouter(): Promise<Awaited<ReturnType<typeof makeRouter>>> {
  return makeRouter('/reconcile')
}

/** 切到某个分类 tab（结果页的分类切换是单选按钮组，不是下拉）。 */
export async function selectKind(wrapper: Wrapper, label: string): Promise<void> {
  const tab = wrapper.findAll('.el-radio-button').find((item) => item.text().includes(label))
  expect(tab).toBeTruthy()
  await tab?.find('input').setValue(true)
  await flushPromises()
}
