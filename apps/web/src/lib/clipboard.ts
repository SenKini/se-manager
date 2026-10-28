/**
 * 复制文本：成功返回 `null`，失败返回一句中文原因（R-028）。
 *
 * 不把异常抛回调用方——浏览器在非 HTTPS / 无焦点 / 用户拒绝授权时会抛英文
 * `DOMException`，直接上屏等于把技术细节甩给用户。与 `lib/confirm.ts` 同一写法。
 */
export async function copyText(text: string): Promise<string | null> {
  const clipboard = navigator.clipboard
  if (!clipboard?.writeText) {
    return '复制失败：浏览器不允许访问剪贴板，请手动选中后复制'
  }
  try {
    await clipboard.writeText(text)
    return null
  } catch {
    return '复制失败：浏览器不允许访问剪贴板，请手动选中后复制'
  }
}
