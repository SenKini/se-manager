/** 空白文本一律转成 null，避免把空串写进库。 */
export function blankToNull(value: string): string | null {
  const text = value.trim()
  return text ? text : null
}
