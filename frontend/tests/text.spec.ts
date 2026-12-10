import { describe, expect, it } from 'vitest'

import { blankToNull } from '@/lib/text'

describe('blankToNull', () => {
  it('空串与纯空白都返回 null', () => {
    expect(blankToNull('')).toBeNull()
    expect(blankToNull('   ')).toBeNull()
  })

  it('null 与 undefined 直接返回 null，不抛错', () => {
    expect(blankToNull(null)).toBeNull()
    expect(blankToNull(undefined)).toBeNull()
  })

  it('去掉首尾空白后返回原文', () => {
    expect(blankToNull(' x ')).toBe('x')
  })
})
