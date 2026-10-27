import { describe, expect, it } from 'vitest'

import { dateIssue, isValidDate } from '@/lib/date'

describe('dateIssue', () => {
  it('日历上不存在的日期被拦下', () => {
    expect(dateIssue('2025-13-45')).toBe('日期不合法：2025-13-45')
    expect(dateIssue('2025-02-30')).toBe('日期不合法：2025-02-30')
  })

  it('闰年的 2 月 29 日合法', () => {
    expect(dateIssue('2024-02-29')).toBeNull()
    expect(isValidDate('2024-02-29')).toBe(true)
  })

  it('格式不对时给格式原因', () => {
    expect(dateIssue('20240101')).toBe('日期格式必须是 YYYY-MM-DD')
    expect(dateIssue('2024/01/01')).toBe('日期格式必须是 YYYY-MM-DD')
  })

  it('空值不报错', () => {
    expect(dateIssue('')).toBeNull()
    expect(dateIssue('   ')).toBeNull()
    expect(dateIssue(null)).toBeNull()
    expect(dateIssue(undefined)).toBeNull()
  })

  it('正常日期不报错', () => {
    expect(dateIssue('2026-01-31')).toBeNull()
    expect(isValidDate('2026-01-31')).toBe(true)
    expect(isValidDate('2025-02-29')).toBe(false)
  })
})
