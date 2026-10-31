import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it } from 'vitest'

import ResourceCardGridSource from '@/features/resource/components/ResourceCardGrid.vue?raw'
import ResourceCardGrid from '@/features/resource/components/ResourceCardGrid.vue'
import type { Resource } from '@/features/resource/types'
import { animeParent, resourceFixture } from './support/resourceFixtures'

function mountGrid(items: Resource[], childTypeIds = new Set<number>()) {
  return mount(ResourceCardGrid, {
    props: { items, childTypeIds },
    global: { plugins: [ElementPlus] },
    attachTo: document.body,
  })
}

function buttonTexts(wrapper: ReturnType<typeof mountGrid>): string[] {
  return wrapper.findAll('button').map((button) => button.text())
}

describe('ResourceCardGrid 完整封面', () => {
  it('封面按 contain 展示，不再裁切成 cover', () => {
    expect(ResourceCardGridSource).toContain('object-fit: contain')
    expect(ResourceCardGridSource).not.toMatch(/object-fit:\s*cover/)
    expect(ResourceCardGridSource).not.toMatch(/\.cover img \{[^}]*position:\s*absolute/)
  })
})

describe('ResourceCardGrid 操作按钮', () => {
  it('卡片上提供打开、编辑、二级、删除，点击按钮不触发卡片编辑', async () => {
    const item = animeParent({ id: 7, file_type_id: 302 })
    const wrapper = mountGrid([item], new Set([203]))
    expect(buttonTexts(wrapper)).toEqual(expect.arrayContaining(['打开', '编辑', '二级', '删除']))

    const open = wrapper.findAll('button').find((button) => button.text() === '打开')
    await open!.trigger('click')
    await flushPromises()

    expect(wrapper.emitted('open')?.[0]).toEqual([item])
    expect(wrapper.emitted('edit')).toBeUndefined()
  })

  it('点击卡片主体进入编辑', async () => {
    const wrapper = mountGrid([resourceFixture()])
    await wrapper.find('.card').trigger('click')
    expect(wrapper.emitted('edit')?.[0]).toEqual([1])
  })

  it('单文件或类型没有二级时不显示「二级」', async () => {
    const fileParent = mountGrid([animeParent({ file_type_id: 301 })], new Set([203]))
    expect(buttonTexts(fileParent)).not.toContain('二级')

    const noChildType = mountGrid([resourceFixture({ type_id: 201, file_type_id: 302 })])
    expect(buttonTexts(noChildType)).not.toContain('二级')
  })
})
