/** 空白文本一律转成 null，避免把空串写进库；后端回传的 null 也直接当空值兜住（R-003）。 */
export function blankToNull(value: string | null | undefined): string | null {
  if (value == null) return null
  const text = value.trim()
  return text ? text : null
}
