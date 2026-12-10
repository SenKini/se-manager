import { mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it } from 'vitest'

import ResourceBatchBar from '@/features/resource/components/ResourceBatchBar.vue'

function bar(ids: number[]) {
  return mount(ResourceBatchBar, {
    props: { ids, total: 45, all: false },
    global: { plugins: [ElementPlus] },
  })
}

describe('ResourceBatchBar 常驻', () => {
  it('没有勾选时仍渲染操作栏，批量按钮禁用', () => {
    const wrapper = bar([])

    expect(wrapper.text()).toContain('已选 0 条，共 45 条')
    for (const test of ['open-resource-batch', 'open-cover-batch', 'batch-delete']) {
      expect(wrapper.get(`[data-test="${test}"]`).attributes('disabled')).toBeDefined()
    }
  })

  it('有勾选时批量按钮可点', () => {
    const wrapper = bar([1, 2])

    expect(wrapper.get('[data-test="batch-delete"]').attributes('disabled')).toBeUndefined()
  })
})
