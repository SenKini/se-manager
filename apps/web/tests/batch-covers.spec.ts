import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ResourceCoverBatchDialog from '@/features/resource/components/ResourceCoverBatchDialog.vue'
import * as resourceApi from '@/features/resource/api'

vi.mock('@/features/resource/api', () => ({ assignCovers: vi.fn() }))

const api = vi.mocked(resourceApi)

async function mountDialog(ids = [1, 2]) {
  const wrapper = mount(ResourceCoverBatchDialog, {
    props: { visible: true, ids },
    global: { plugins: [ElementPlus] },
    attachTo: document.body,
  })
  await new Promise((resolve) => setTimeout(resolve, 100))
  return wrapper
}

function click(selector: string) {
  const button = document.querySelector<HTMLButtonElement>(selector)
  expect(button).not.toBeNull()
  button!.click()
}

beforeEach(() => {
  vi.clearAllMocks()
  document.body.innerHTML = ''
})

describe('ResourceCoverBatchDialog', () => {
  it('默认按同目录同名图分配，成功后关闭并通知刷新', async () => {
    api.assignCovers.mockResolvedValue({ updated: [1, 2], skipped: [] })
    const wrapper = await mountDialog()

    click('[data-test="cover-assign"]')
    await flushPromises()

    expect(api.assignCovers).toHaveBeenCalledWith([1, 2], 'same_name')
    expect(wrapper.emitted('applied')).toHaveLength(1)
    expect(wrapper.emitted('update:visible')?.[0]).toEqual([false])
  })

  it('切到目录首图后按 first_in_dir 提交', async () => {
    api.assignCovers.mockResolvedValue({ updated: [1, 2], skipped: [] })
    const wrapper = await mountDialog()

    wrapper.findComponent({ name: 'ElRadioGroup' }).vm.$emit('update:modelValue', 'first_in_dir')
    await flushPromises()
    click('[data-test="cover-assign"]')
    await flushPromises()

    expect(api.assignCovers).toHaveBeenCalledWith([1, 2], 'first_in_dir')
  })

  it('超过 200 条时按批串行提交并合并结果', async () => {
    const ids = Array.from({ length: 250 }, (_, index) => index + 1)
    api.assignCovers.mockImplementation(async (batch) => ({ updated: batch, skipped: [] }))
    const wrapper = await mountDialog(ids)

    click('[data-test="cover-assign"]')
    await flushPromises()

    expect(api.assignCovers).toHaveBeenCalledTimes(2)
    expect(api.assignCovers.mock.calls[0]![0]).toHaveLength(200)
    expect(api.assignCovers.mock.calls[1]![0]).toHaveLength(50)
    expect(wrapper.emitted('applied')).toHaveLength(1)
  })

  it('部分未命中时列出原因，关闭后才通知刷新', async () => {
    api.assignCovers.mockResolvedValue({
      updated: [1],
      skipped: [{ id: 2, code: 'COMIC_000002', reason: '目录内没有图片' }],
    })
    const wrapper = await mountDialog()

    click('[data-test="cover-assign"]')
    await flushPromises()

    expect(document.body.textContent).toContain('已分配 1 条，1 条未找到封面')
    expect(document.body.textContent).toContain('COMIC_000002：目录内没有图片')
    expect(wrapper.emitted('applied')).toBeUndefined()

    const close = Array.from(document.querySelectorAll('button')).find(
      (button) => button.textContent?.trim() === '关闭',
    )
    expect(close).toBeTruthy()
    close!.click()
    await flushPromises()
    expect(wrapper.emitted('applied')).toHaveLength(1)
  })
})
