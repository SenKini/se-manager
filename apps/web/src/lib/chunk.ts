/** 批量提交按批切片：后端单次最多 200 条，超出的由前端串行分批（D-10）。 */

export const BATCH_SIZE = 200

export function chunk<T>(items: T[], size = BATCH_SIZE): T[][] {
  const step = size > 0 ? size : BATCH_SIZE
  const batches: T[][] = []
  for (let index = 0; index < items.length; index += step) {
    batches.push(items.slice(index, index + step))
  }
  return batches
}

/** 串行执行，保留批次顺序，便于把结果按原顺序合并。 */
export async function runChunks<T, R>(
  items: T[],
  size: number,
  fn: (batch: T[]) => Promise<R>,
): Promise<R[]> {
  const results: R[] = []
  for (const batch of chunk(items, size)) {
    results.push(await fn(batch))
  }
  return results
}
