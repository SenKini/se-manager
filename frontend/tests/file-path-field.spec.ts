import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { describe, expect, it, vi } from 'vitest'

import ResourceFilePathFieldSource from '@/features/resource/components/ResourceFilePathField.vue?raw'
import ResourceFilePathField from '@/features/resource/components/ResourceFilePathField.vue'
import * as resourceApi from '@/features/resource/api'

vi.mock('@/features/resource/api', () => ({
  pickFile: vi.fn(),
  pickDirectory: vi.fn(),
}))

const api = vi.mocked(resourceApi)

function mountField() {
  return mount(ResourceFilePathField, {
    props: { modelValue: '' },
    global: { plugins: [ElementPlus] },
    attachTo: document.body,
  })
}

describe('ResourceFilePathField 单按钮入口', () => {
  it('输入框尾部只有一个按钮，文件/目录收进下拉', () => {
    expect((ResourceFilePathFieldSource.match(/<el-button/g) ?? []).length).toBe(1)

    const wrapper = mountField()
    const buttons = wrapper.findAll('.el-input-group__append button')
    expect(buttons).toHaveLength(1)
    expect(buttons[0]!.text()).toContain('选择路径')
  })

  it('下拉选文件与目录分别调用对应接口', async () => {
    api.pickFile.mockResolvedValue('D:/media/book.cbz')
    api.pickDirectory.mockResolvedValue('D:/media/book')
    const wrapper = mountField()
    const dropdown = wrapper.findComponent({ name: 'ElDropdown' })

    dropdown.vm.$emit('command', 'file')
    await flushPromises()
    expect(api.pickFile).toHaveBeenCalledTimes(1)
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['D:/media/book.cbz'])

    dropdown.vm.$emit('command', 'dir')
    await flushPromises()
    expect(api.pickDirectory).toHaveBeenCalledTimes(1)
    expect(wrapper.emitted('update:modelValue')?.[1]).toEqual(['D:/media/book'])
  })
})
