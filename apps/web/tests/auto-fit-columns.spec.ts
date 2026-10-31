import { mount } from '@vue/test-utils'
import { defineComponent, h, withDirectives } from 'vue'
import { describe, expect, it } from 'vitest'

import {
  MAX_COLUMN_WIDTH,
  MIN_COLUMN_WIDTH,
  autoFitColumns,
  clampColumnWidth,
  fitColumnWidths,
} from '@/lib/autoFitColumns'

describe('clampColumnWidth', () => {
  it('把宽度收进上下限', () => {
    expect(clampColumnWidth(10)).toBe(MIN_COLUMN_WIDTH)
    expect(clampColumnWidth(150)).toBe(150)
    expect(clampColumnWidth(9999)).toBe(MAX_COLUMN_WIDTH)
  })
})

describe('autoFitColumns directive', () => {
  it('从组件实例的 expose 里拿到 table store', async () => {
    let accessed = false
    const Child = defineComponent({
      setup(_props, { expose }) {
        expose({
          store: {
            get states() {
              accessed = true
              return { columns: { value: [] } }
            },
          },
        })
        return () => h('div', 'table')
      },
    })

    const Host = defineComponent({
      setup() {
        return () => withDirectives(h(Child), [[autoFitColumns]])
      },
    })

    mount(Host)
    await new Promise((resolve) => setTimeout(resolve, 30))

    expect(accessed).toBe(true)
  })
})

describe('fitColumnWidths', () => {
  it('空间富余时变宽但不超过单列上限', () => {
    const result = fitColumnWidths([100, 100], 1000)

    expect(result).toEqual([MAX_COLUMN_WIDTH, MAX_COLUMN_WIDTH])
  })

  it('空间富余时按现有宽度比例分配', () => {
    const result = fitColumnWidths([100, 50], 225)
    const total = result.reduce((sum, width) => sum + width, 0)

    expect(total).toBeCloseTo(225, 5)
    expect(result[0]).toBeGreaterThan(result[1] ?? 0)
  })

  it('空间紧张时按比例收窄到目标宽度', () => {
    const result = fitColumnWidths([300, 300], 400)
    const total = result.reduce((sum, width) => sum + width, 0)

    expect(total).toBeCloseTo(400, 5)
    expect(result).toEqual([200, 200])
  })

  it('收窄到最小宽度为止，剩余交给横向滚动', () => {
    expect(fitColumnWidths([100, 100], 120)).toEqual([MIN_COLUMN_WIDTH, MIN_COLUMN_WIDTH])
  })
})
