import { mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it, vi } from 'vitest'

import SelectAllBanner from '@/components/SelectAllBanner.vue'
import { collectIds } from '@/lib/selectAll'

function banner(selected: number, total: number, all: boolean) {
  return mount(SelectAllBanner, {
    props: { selected, total, all },
    global: { plugins: [ElementPlus] },
  })
}

describe('SelectAllBanner 三态', () => {
  it('没有勾选时提示总数并给出「选择全部」', () => {
    const wrapper = banner(0, 250, false)
    expect(wrapper.text()).toContain('已选 0 条，共 250 条')
    expect(wrapper.find('[data-test="select-all"]').text()).toContain('选择全部 250 条')
    expect(wrapper.find('[data-test="clear-all"]').exists()).toBe(false)
  })

  it('只勾选了当前页时仍可「选择全部」，点击抛出 select-all', async () => {
    const wrapper = banner(20, 250, false)
    expect(wrapper.text()).toContain('已选 20 条，共 250 条')

    await wrapper.find('[data-test="select-all"]').trigger('click')

    expect(wrapper.emitted('select-all')).toHaveLength(1)
  })

  it('已全选时只给「取消全选」，点击抛出 clear', async () => {
    const wrapper = banner(250, 250, true)
    expect(wrapper.text()).toContain('已选 250 条，共 250 条')
    expect(wrapper.find('[data-test="select-all"]').exists()).toBe(false)

    await wrapper.find('[data-test="clear-all"]').trigger('click')

    expect(wrapper.emitted('clear')).toHaveLength(1)
  })

  it('列表为空时只提示 0 条，全选不可点', () => {
    const wrapper = banner(0, 0, false)

    expect(wrapper.text()).toContain('已选 0 条，共 0 条')
    expect(wrapper.get('[data-test="select-all"]').attributes('disabled')).toBeDefined()
  })
})

function pagedFetch(total: number, overrides: Record<number, { id: number }[]> = {}) {
  return vi.fn(async (page: number, size: number) => {
    const start = (page - 1) * size
    const count = Math.max(0, Math.min(size, total - start))
    const items = Array.from({ length: count }, (_, index) => ({ id: start + index + 1 }))
    return { items: overrides[page] ?? items, total }
  })
}

describe('collectIds', () => {
  it('total=250 时按 200 与 50 两批拉取，返回 250 个不重复 id', async () => {
    const fetchPage = pagedFetch(250)

    const ids = await collectIds(fetchPage)

    expect(fetchPage.mock.calls).toEqual([
      [1, 200],
      [2, 200],
    ])
    expect(ids).toHaveLength(250)
    expect(new Set(ids).size).toBe(250)
    expect(ids[0]).toBe(1)
    expect(ids[ids.length - 1]).toBe(250)
  })

  it('结果是空的时只请求一次', async () => {
    const fetchPage = pagedFetch(0)

    const ids = await collectIds(fetchPage)

    expect(fetchPage.mock.calls).toEqual([[1, 200]])
    expect(ids).toEqual([])
  })

  it('跨页重复的 id 只保留第一次出现', async () => {
    const fetchPage = pagedFetch(240, { 2: [{ id: 1 }, { id: 201 }] })

    const ids = await collectIds(fetchPage)

    expect(ids).toHaveLength(201)
    expect(ids.filter((id) => id === 1)).toHaveLength(1)
  })
})
