import { ElMessageBox } from 'element-plus'
import { describe, expect, it, vi } from 'vitest'

import { confirmArchive } from '@/features/archive/confirm'
import type { ArchiveBatchItem } from '@/features/archive/types'

const rows: ArchiveBatchItem[] = [
  {
    key: 'scan-1',
    display_path: 'D:/arc/Comic.zip',
    title: 'Comic',
    type_id: 201,
    size_bytes: 1,
    modified_at: '',
    child_options: [],
    children: [{ name: '01.mp4' }],
    author_id: 1,
  },
]

describe('confirmArchive', () => {
  it('覆盖模式文案带后端给的资源数与文件数', async () => {
    const spy = vi.spyOn(ElMessageBox, 'confirm').mockResolvedValue('confirm' as never)

    await confirmArchive('replace', rows, {
      authors: ['某某'],
      resources: 2,
      children: 1,
      files: 3,
    })

    const message = String(spy.mock.calls[0]?.[0])
    expect(message).toContain('2 条资源')
    expect(message).toContain('含 1 条二级')
    expect(message).toContain('3 个文件')
    expect(message).toContain('不可撤销')
    expect(message).toContain('自动备份数据库')
    spy.mockRestore()
  })

  it('增量模式文案只描述本次写入条数', async () => {
    const spy = vi.spyOn(ElMessageBox, 'confirm').mockResolvedValue('confirm' as never)

    await confirmArchive('incremental', rows)

    const message = String(spy.mock.calls[0]?.[0])
    expect(message).toContain('1 条一级资源')
    expect(message).not.toContain('不可撤销')
    spy.mockRestore()
  })
})
