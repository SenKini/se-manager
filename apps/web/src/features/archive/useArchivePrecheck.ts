import { ref } from 'vue'

import { precheckArchive } from './api'
import type { ArchiveItemInput, ArchiveMode, ArchivePrecheck, ArchiveSource } from './types'

/** 归档前预检：把后端结论搬成「能不能点确认」与可读的失败清单。 */
export function useArchivePrecheck() {
  const issues = ref<string[]>([])
  const loading = ref(false)

  async function run(
    source: ArchiveSource,
    mode: ArchiveMode,
    items: ArchiveItemInput[],
  ): Promise<ArchivePrecheck> {
    loading.value = true
    try {
      const preview = await precheckArchive(source, items, mode)
      issues.value = preview.issues.map((issue) => `${issue.title}：${issue.reason}`)
      return preview
    } finally {
      loading.value = false
    }
  }

  function reset(): void {
    issues.value = []
  }

  return { issues, loading, run, reset }
}
