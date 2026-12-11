export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
}

async function readError(response: Response): Promise<ApiError> {
  try {
    const payload = (await response.json()) as {
      code?: string
      message?: string
      details?: unknown
    }
    return new ApiError(
      response.status,
      payload.code ?? 'unknown_error',
      payload.message ?? response.statusText,
      payload.details,
    )
  } catch {
    return new ApiError(response.status, 'unknown_error', response.statusText)
  }
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await send(path, options)

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export interface FileResponse {
  blob: Blob
  filename: string | null
}

/** 二进制响应（xlsx 导出）：错误仍按 JSON 解析，成功时返回文件与下载名。 */
export async function requestFile(
  path: string,
  options: RequestOptions = {},
): Promise<FileResponse> {
  const response = await send(path, options)
  return { blob: await response.blob(), filename: filenameOf(response) }
}

async function send(path: string, options: RequestOptions): Promise<Response> {
  const headers = new Headers(options.headers)
  let body: BodyInit | undefined

  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(options.body)
  }

  const response = await fetch('/api' + path, { ...options, headers, body })
  if (!response.ok) {
    throw await readError(response)
  }
  return response
}

function filenameOf(response: Response): string | null {
  const header = response.headers.get('Content-Disposition') ?? ''
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(header)
  if (!match?.[1]) return null
  try {
    return decodeURIComponent(match[1])
  } catch {
    return match[1]
  }
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: 'POST', body }),
  put: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PATCH', body }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
}
