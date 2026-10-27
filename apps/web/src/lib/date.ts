/** 日期串（YYYY-MM-DD）的格式与日历合法性判断，前后端共用同一套文案口径。 */

const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/

/** 格式正确且是真实存在的日历日（`2025-02-30`、`2025-13-45` 都不算）。 */
export function isValidDate(text: string): boolean {
  if (!DATE_PATTERN.test(text)) return false
  const [year, month, day] = text.split('-').map(Number) as [number, number, number]
  const parsed = new Date(Date.UTC(year, month - 1, day))
  return (
    parsed.getUTCFullYear() === year &&
    parsed.getUTCMonth() === month - 1 &&
    parsed.getUTCDate() === day
  )
}

/** 空值不算问题；非空时返回第一条原因，`null` 表示没问题。 */
export function dateIssue(text: string | null | undefined): string | null {
  const value = (text ?? '').trim()
  if (!value) return null
  if (!DATE_PATTERN.test(value)) return '日期格式必须是 YYYY-MM-DD'
  if (!isValidDate(value)) return `日期不合法：${value}`
  return null
}
