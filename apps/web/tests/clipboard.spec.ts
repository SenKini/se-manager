import { afterEach, describe, expect, it, vi } from 'vitest'

import { copyText } from '@/lib/clipboard'

/** 装一个假的 `navigator.clipboard`；`writeText` 省略即模拟浏览器不支持。 */
function stubClipboard(writeText?: (text: string) => Promise<void>) {
  const original = navigator.clipboard
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: writeText ? { writeText } : undefined,
  })
  return () => {
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: original })
  }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('copyText', () => {
  it('写入成功时返回 null', async () => {
    const restore = stubClipboard(() => Promise.resolve())

    expect(await copyText('a')).toBeNull()
    restore()
  })

  it('writeText 失败时返回中文原因，不抛异常', async () => {
    const restore = stubClipboard(() => Promise.reject(new DOMException('writeText 被拒绝')))

    const reason = await copyText('a')

    expect(reason).toContain('复制失败')
    expect(reason).not.toContain('DOMException')
    restore()
  })

  it('浏览器没有 clipboard 时返回中文原因', async () => {
    const restore = stubClipboard()

    const reason = await copyText('a')

    expect(reason).toContain('复制失败')
    restore()
  })
})
