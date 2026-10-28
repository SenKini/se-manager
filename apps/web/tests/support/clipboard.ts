/**
 * 装一个假的 `navigator.clipboard`；不传 `writeText` 即模拟浏览器根本不支持。
 * 返回还原函数——jsdom 里 `navigator.clipboard` 本就不存在，不还原会污染别的用例。
 */
export function stubClipboard(writeText?: (text: string) => Promise<void>): () => void {
  const original = navigator.clipboard
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: writeText ? { writeText } : undefined,
  })
  return () => {
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: original })
  }
}

/** 页面上当前弹出的 ElMessage 文本（ElMessage 挂在 body 上，不在组件树里）。 */
export function messages(): string[] {
  return [...document.querySelectorAll('.el-message__content')].map(
    (node) => node.textContent ?? '',
  )
}
