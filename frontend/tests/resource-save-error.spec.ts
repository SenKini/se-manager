import { describe, expect, it } from 'vitest'

import { ApiError } from '@/lib/apiError'
import { describeSaveError } from '@/features/resource/form'

describe('resource save errors', () => {
  it('编号冲突用稳定错误码给中文提示', () => {
    const error = new ApiError(409, 'resource_code_conflict', '编号已存在：COMIC_000001')

    expect(describeSaveError(error)).toBe('该资源编号已被占用，请更换编号后重试')
  })

  it('其它错误保留后端消息', () => {
    const error = new ApiError(400, 'invalid_request', '标题不能为空')

    expect(describeSaveError(error)).toBe('标题不能为空')
  })

  it('非接口异常按消息展示', () => {
    expect(describeSaveError(new Error('网络异常'))).toBe('网络异常')
    expect(describeSaveError('未知失败')).toBe('未知失败')
  })
})
