import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { describe, expect, it, vi } from 'vitest'

import * as fieldApi from '@/features/field/api'
import FieldListView from '@/features/field/pages/FieldListView.vue'
import type { FieldDefinition, FieldGroup } from '@/features/field/types'

vi.mock('@/features/field/api', () => ({
  listGroups: vi.fn(),
  listFields: vi.fn(),
  createField: vi.fn(),
  updateField: vi.fn(),
  deleteFields: vi.fn(),
  FIELD_TYPE_LABELS: { text: '文本', date: '日期', number: '数字' },
}))

const api = vi.mocked(fieldApi)

const groups: FieldGroup[] = [
  { id: 201, key: 'COMIC', label: '漫画', parent_id: 2, field_count: 1 },
  { id: 203, key: 'ANIME', label: '动画', parent_id: 2, field_count: 0 },
]

const fields: FieldDefinition[] = [
  {
    id: 9,
    type_id: 201,
    key: 'pages',
    label: '页数',
    type: 'number',
    sort_order: 0,
    value_count: 2,
  },
]

const routes: RouteRecordRaw[] = [
  { path: '/fields', name: 'fields', component: FieldListView },
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
  { path: '/logs', name: 'logs', component: { template: '<div />' } },
]

async function mountPage() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/fields')
  await router.isReady()
  const wrapper = mount(FieldListView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return wrapper
}

describe('FieldListView', () => {
  it('渲染资源类型与选中类型的字段', async () => {
    api.listGroups.mockResolvedValue(groups)
    api.listFields.mockResolvedValue(fields)
    const wrapper = await mountPage()
    const text = wrapper.text()
    expect(text).toContain('漫画')
    expect(text).toContain('动画')
    expect(text).toContain('页数')
    expect(text).toContain('数字')
    expect(text).toContain('2 个资源类型')
    expect(api.listFields).toHaveBeenCalledWith(201)
  })

  it('二级资源类型分组标「二级」，一级不标', async () => {
    api.listGroups.mockResolvedValue([
      { id: 203, key: 'ANIME', label: '动画', parent_id: 2, field_count: 0 },
      { id: 606, key: 'EPISODE', label: '剧集', parent_id: 203, field_count: 0 },
    ])
    api.listFields.mockResolvedValue([])
    const wrapper = await mountPage()
    const items = wrapper.findAll('.side-item')
    expect(items).toHaveLength(2)
    expect(items[0]!.text()).not.toContain('二级')
    expect(items[1]!.text()).toContain('二级')
  })

  it('删除字段时调用批量删除接口', async () => {
    api.listGroups.mockResolvedValue(groups)
    api.listFields.mockResolvedValue(fields)
    api.deleteFields.mockResolvedValue({ deleted: [9] })
    const wrapper = await mountPage()
    const remove = wrapper.findAll('button').filter((btn) => btn.text() === '删除')
    await remove[0]!.trigger('click')
    await flushPromises()
    const confirm = document.querySelector('.el-message-box__btns .el-button--primary')
    expect(confirm).not.toBeNull()
    ;(confirm as HTMLElement).click()
    await flushPromises()
    expect(api.deleteFields).toHaveBeenCalledWith([9])
  })
})
