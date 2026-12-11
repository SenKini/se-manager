import { requestFile } from './client'

export function triggerDownload(path: string): void {
  const link = document.createElement('a')
  link.href = '/api' + path
  link.download = ''
  link.rel = 'noopener'
  document.body.append(link)
  link.click()
  link.remove()
}

/** 带请求体的导出（归档清单这类由前端提供数据的表格）。 */
export async function downloadPost(
  path: string,
  body: unknown,
  fallbackName: string,
): Promise<void> {
  const file = await requestFile(path, { method: 'POST', body })
  saveBlob(file.blob, file.filename ?? fallbackName)
}

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.rel = 'noopener'
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function queryString(params: Record<string, string | number | null | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    search.set(key, String(value))
  }
  const text = search.toString()
  return text ? '?' + text : ''
}
