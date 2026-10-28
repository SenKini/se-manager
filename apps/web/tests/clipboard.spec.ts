import { describe, expect, it } from 'vitest'

import { copyText } from '@/lib/clipboard'
import { stubClipboard } from './support/clipboard'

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
