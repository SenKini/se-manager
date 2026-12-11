<script setup lang="ts">
import { computed } from 'vue'

import SheetReportPanel from '@/features/impexp/components/SheetReportPanel.vue'

import type { ArchiveSheetReport } from '../types'

const visible = defineModel<boolean>('visible', { required: true })
const props = defineProps<{
  fileName: string
  report: ArchiveSheetReport | null
  currentCount: number
  parsing: boolean
  importing: boolean
  error: string
}>()

const emit = defineEmits<{
  import: []
  template: []
  retry: []
}>()

const warningTotal = computed(
  () => props.report?.warning_total ?? props.report?.warnings?.length ?? 0,
)
const stats = computed(() => {
  const report = props.report
  return [
    { label: '总行数', value: report?.total ?? 0 },
    { label: '一级条目', value: report?.valid ?? 0 },
    { label: '二级条目', value: report?.children ?? 0 },
    { label: '错误', value: report?.errors.length ?? 0, bad: (report?.errors.length ?? 0) > 0 },
    { label: '提醒', value: warningTotal.value },
  ]
})
const canImport = computed(
  () =>
    props.report !== null &&
    props.report.errors.length === 0 &&
    props.report.valid > 0 &&
    !props.parsing &&
    !props.importing,
)
</script>

<template>
  <el-dialog
    v-model="visible"
    title="导入归档清单"
    width="760px"
    :close-on-click-modal="false"
  >
    <p class="lead">
      文件：<span class="file">{{ fileName }}</span> · 当前清单 {{ currentCount }} 条。
      导入会用文件里的一级条目替换当前清单，不会立即归档。
    </p>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon class="error" />

    <div v-if="parsing" v-loading="true" class="loading">正在解析表格…</div>
    <SheetReportPanel
      v-else-if="report"
      :stats="stats"
      :errors="report.errors"
      :warnings="report.warnings ?? []"
      :warning-total="warningTotal"
      error-title="有无法解析的行，修正表格后重新导入；本次不会改动当前清单。"
      success-title="文件可导入，确认后会替换当前清单。"
      warning-title="有 Excel 自动类型转换提醒；核对无误后可以继续。"
    />

    <template #footer>
      <div class="foot">
        <el-button @click="emit('template')">下载模板</el-button>
        <el-button :disabled="importing" @click="emit('retry')">重新选择文件</el-button>
        <span class="spacer" />
        <el-button :disabled="importing" @click="visible = false">取消</el-button>
        <el-button
          type="primary"
          data-test="archive-sheet-apply"
          :disabled="!canImport"
          :loading="importing"
          @click="emit('import')"
        >
          导入并替换清单
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.lead {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--mute);
}

.file {
  font-family: var(--font-mono);
  color: var(--ink);
}

.error {
  margin-bottom: 10px;
}

.loading {
  min-height: 120px;
  padding: 24px;
  font-size: 12px;
  color: var(--mute);
}

.foot {
  display: flex;
  align-items: center;
  gap: 9px;
}

.spacer {
  flex: 1;
}
</style>
