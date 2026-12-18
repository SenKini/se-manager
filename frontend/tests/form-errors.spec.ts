import { describe, expect, it } from 'vitest'

import { ApiError } from '@/lib/apiError'
import { describeError, useFormError } from '@/lib/formErrors'

describe('useFormError', () => {
  it('set 之后 clear 变空', () => {
    const { message, set, clear } = useFormError()
    set(new ApiError(400, 'config_invalid', '目录不可写'))
    expect(message.value).toBe('目录不可写')

    clear()
    expect(message.value).toBe('')
  })

  it('连续 set 覆盖旧值', () => {
    const { message, set } = useFormError()
    set('标题不能为空')
    expect(message.value).toBe('标题不能为空')

    set(new Error('该路径不是目录'))
    expect(message.value).toBe('该路径不是目录')
  })
})

describe('describeError', () => {
  it('接口错误取后端消息，非异常也能给出文案', () => {
    expect(describeError(new ApiError(409, 'conflict', '编号已被占用'))).toBe('编号已被占用')
    expect(describeError(new Error('boom'))).toBe('boom')
    expect(describeError('直接给的文案')).toBe('直接给的文案')
  })
})
