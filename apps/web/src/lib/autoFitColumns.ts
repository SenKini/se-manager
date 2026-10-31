/**
 * el-table 列宽自适应：按单元格内容量出自然宽度，限制在 [MIN_COLUMN_WIDTH, MAX_COLUMN_WIDTH]，
 * 再把表格剩余宽度按比例摊给各列（同样不超过上限）。
 *
 * 操作列（label=操作 / fixed=right）与选择、展开等 type 列保持声明时的宽度，不参与自适应。
 * 用法：<el-table v-auto-fit-columns>；指令在 main.ts 全局注册。
 */
import type { Directive } from 'vue'
import { nextTick } from 'vue'

export const MIN_COLUMN_WIDTH = 72
export const MAX_COLUMN_WIDTH = 320

const MEASURE_BUFFER = 2
const SORT_ICON_WIDTH = 16
const MAX_MEASURED_ROWS = 50

interface TableColumnLike {
  label?: string
  type?: string
  fixed?: string | boolean
  sortable?: string | boolean
  width?: string | number
  minWidth?: string | number
  realWidth?: number | null
}

interface TableLike {
  doLayout?: () => void
  store?: { states: { columns: { value: TableColumnLike[] } } }
}

interface FitState {
  frame: number
  table: TableLike | null
  observer: ResizeObserver | null
}

const states = new WeakMap<HTMLElement, FitState>()

/** 把内容宽度收进允许区间；测量失败时退回最小宽度。 */
export function clampColumnWidth(width: number): number {
  if (!Number.isFinite(width)) return MIN_COLUMN_WIDTH
  return Math.min(MAX_COLUMN_WIDTH, Math.max(MIN_COLUMN_WIDTH, Math.ceil(width)))
}

function adjustableIndices(widths: number[], grow: boolean): number[] {
  return widths
    .map((width, index) => {
      if (grow) return width < MAX_COLUMN_WIDTH ? index : -1
      return width > MIN_COLUMN_WIDTH ? index : -1
    })
    .filter((index) => index >= 0)
}

/** 把一档差距按比例分给还能伸缩的列，返回实际伸缩的量。 */
function resizeOnce(widths: number[], gap: number): number {
  const grow = gap > 0
  const indices = adjustableIndices(widths, grow)
  if (indices.length === 0) return 0

  const base = indices.reduce((sum, index) => sum + (widths[index] ?? 0), 0) || 1
  let moved = 0
  for (const index of indices) {
    const width = widths[index] ?? 0
    const room = grow ? MAX_COLUMN_WIDTH - width : width - MIN_COLUMN_WIDTH
    const share = Math.min(room, (Math.abs(gap) * width) / base)
    widths[index] = width + (grow ? share : -share)
    moved += share
  }
  return moved
}

/**
 * 把列宽摊到目标宽度：空间富余时按比例变宽、空间紧张时按比例收窄，
 * 始终限制在 [MIN_COLUMN_WIDTH, MAX_COLUMN_WIDTH]；全部触底后剩余部分交给横向滚动。
 */
export function fitColumnWidths(widths: number[], target: number): number[] {
  const result = [...widths]
  let gap = target - result.reduce((sum, width) => sum + width, 0)
  let guard = 0

  while (Math.abs(gap) > 1 && guard < 8) {
    guard += 1
    const moved = resizeOnce(result, gap)
    if (moved <= 0) break
    gap += gap > 0 ? -moved : moved
  }

  return result
}

function isFixedColumn(column: TableColumnLike): boolean {
  return Boolean(column.type) || column.fixed === 'right' || column.label === '操作'
}

function readNumber(value: string | number | null | undefined, fallback: number): number {
  const parsed = typeof value === 'number' ? value : Number.parseFloat(String(value ?? ''))
  return Number.isFinite(parsed) ? parsed : fallback
}

/**
 * 克隆单元格内容并强制单行，量出不受当前列宽影响的自然宽度。
 * 克隆节点挂在原单元格里，字体、行内标记等样式都按原样继承。
 */
function measureCell(cell: HTMLElement | undefined, sortable: boolean): number {
  if (!cell) return MIN_COLUMN_WIDTH

  const clone = cell.cloneNode(true) as HTMLElement
  clone.style.position = 'absolute'
  clone.style.visibility = 'hidden'
  clone.style.left = '0'
  clone.style.top = '0'
  clone.style.display = 'inline-block'
  clone.style.width = 'auto'
  clone.style.maxWidth = 'none'
  clone.style.whiteSpace = 'nowrap'
  clone.style.overflow = 'visible'
  cell.appendChild(clone)

  const width = clone.getBoundingClientRect().width
  clone.remove()

  return Math.ceil(width) + MEASURE_BUFFER + (sortable ? SORT_ICON_WIDTH : 0)
}

function measureColumns(table: HTMLElement, columns: TableColumnLike[]): number[] {
  const headerCells = Array.from(
    table.querySelectorAll<HTMLElement>('.el-table__header th.el-table__cell .cell'),
  )
  const rows = Array.from(table.querySelectorAll<HTMLElement>('.el-table__body tbody tr')).slice(
    0,
    MAX_MEASURED_ROWS,
  )

  return columns.map((column, index) => {
    if (isFixedColumn(column)) return 0

    let width = measureCell(headerCells[index], Boolean(column.sortable))
    for (const row of rows) {
      const cells = row.querySelectorAll<HTMLElement>('td.el-table__cell .cell')
      width = Math.max(width, measureCell(cells[index], false))
    }
    return width
  })
}

function applyWidths(tableElement: HTMLElement, table: TableLike): void {
  const columns = table.store?.states.columns.value
  if (!columns || columns.length === 0) return

  const available = tableElement.clientWidth
  if (available <= 0) return

  const measured = measureColumns(tableElement, columns)
  const fixedWidth = columns.reduce((sum, column) => {
    if (!isFixedColumn(column)) return sum
    return sum + readNumber(column.realWidth ?? column.width ?? column.minWidth, 80)
  }, 0)

  const autoIndices = columns
    .map((column, index) => (isFixedColumn(column) ? -1 : index))
    .filter((index) => index >= 0)
  const based = autoIndices.map((index) => clampColumnWidth(measured[index] ?? MIN_COLUMN_WIDTH))
  const fitted = fitColumnWidths(based, Math.max(0, available - fixedWidth))

  let changed = false
  autoIndices.forEach((columnIndex, order) => {
    const column = columns[columnIndex]
    if (!column) return
    const width = Math.round(fitted[order] ?? MIN_COLUMN_WIDTH)
    if (column.width !== width) {
      column.width = width
      changed = true
    }
  })

  // 宽度写回列配置后要重排一次，表头与表体的 colgroup 才会同步。
  if (changed) table.doLayout?.()
}

function nextFrame(callback: () => void): number {
  if (typeof requestAnimationFrame === 'function') return requestAnimationFrame(callback)
  return window.setTimeout(callback, 0)
}

function cancelFrame(frame: number): void {
  if (typeof cancelAnimationFrame === 'function') cancelAnimationFrame(frame)
  else window.clearTimeout(frame)
}

function schedule(tableElement: HTMLElement, state: FitState): void {
  if (state.frame) cancelFrame(state.frame)

  state.frame = nextFrame(() => {
    state.frame = 0
    void nextTick(() => {
      if (state.table) applyWidths(tableElement, state.table)
    })
  })
}

interface VueHost {
  exposed?: unknown
  parent?: VueHost | null
}

/**
 * 从根元素找回 el-table 组件实例：指令挂在组件上时，Vue 只把根 DOM 交给指令，
 * 组件的 expose（store / doLayout）要从根元素的 __vueParentComponent 往上找。
 */
function tableFromElement(tableElement: HTMLElement): TableLike | null {
  let host: VueHost | null =
    (tableElement as HTMLElement & { __vueParentComponent?: VueHost }).__vueParentComponent ?? null
  while (host) {
    const exposed = host.exposed as unknown as TableLike | null | undefined
    if (exposed?.store) return exposed
    host = host.parent ?? null
  }
  return null
}

export const autoFitColumns: Directive<HTMLElement> = {
  mounted(tableElement) {
    const state: FitState = { frame: 0, table: tableFromElement(tableElement), observer: null }
    if (typeof ResizeObserver !== 'undefined') {
      state.observer = new ResizeObserver(() => schedule(tableElement, state))
      state.observer.observe(tableElement)
    }
    states.set(tableElement, state)
    schedule(tableElement, state)
  },
  updated(tableElement) {
    const state = states.get(tableElement)
    if (!state) return
    state.table = tableFromElement(tableElement) ?? state.table
    schedule(tableElement, state)
  },
  unmounted(tableElement) {
    const state = states.get(tableElement)
    if (state?.frame) cancelFrame(state.frame)
    state?.observer?.disconnect()
    states.delete(tableElement)
  },
}
