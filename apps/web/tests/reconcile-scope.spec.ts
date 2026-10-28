import { describe, expect, it } from 'vitest'

import { scopeNote } from '@/features/reconcile/scopeNote'
import { DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE } from '@/features/reconcile/types'

describe('scopeNote', () => {
  it('归档目录说明未登记文件属预期', () => {
    const note = scopeNote(DIR_TYPE_ARCHIVE)

    expect(note).toContain('属预期')
    expect(note).toContain('未登记文件')
  })

  it('资源目录说明文件缺失的判定', () => {
    const note = scopeNote(DIR_TYPE_RESOURCE)

    expect(note).toContain('文件缺失')
    expect(note).not.toContain('属预期')
  })

  it('未知目录类型不说话', () => {
    expect(scopeNote(0)).toBe('')
  })
})
