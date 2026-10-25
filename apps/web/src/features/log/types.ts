export interface LogSummary {
  id: number
  time: string
  type: string
  summary: string
}

export interface LogDetail {
  id: number
  time: string
  type: string
  content: string
}

export interface LogPage {
  items: LogSummary[]
  total: number
  page: number
  size: number
}

export interface LogListParams {
  page?: number
  size?: number
  level?: string
  keyword?: string
  date_from?: string
  date_to?: string
}
