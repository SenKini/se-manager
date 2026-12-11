<script setup lang="ts">
import { computed } from 'vue'

import SheetReportPanel from './SheetReportPanel.vue'
import type { ImportReport } from '../types'

const props = defineProps<{ report: ImportReport }>()

const warningTotal = computed(
  () => props.report.warning_total ?? props.report.warnings?.length ?? 0,
)
const stats = computed(() => [
  { label: '总行数', value: props.report.total },
  { label: '可导入', value: props.report.valid },
  { label: '错误', value: props.report.errors.length, bad: props.report.errors.length > 0 },
  { label: '提醒', value: warningTotal.value, bad: false },
])
</script>

<template>
  <div class="wrap">
    <SheetReportPanel
      :stats="stats"
      :errors="report.errors"
      :warnings="report.warnings ?? []"
      :warning-total="warningTotal"
      :error-title="
        '预检未通过：存在 ' +
        report.errors.length +
        ' 行无法解析。修正后重新预检，整批不会写入。'
      "
      success-title="预检通过，可以开始导入。"
      warning-title="有 Excel 自动类型转换提醒；核对无误后可以继续导入。"
    />
  </div>
</template>

<style scoped>
.wrap {
  padding: 4px 20px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
}
</style>
