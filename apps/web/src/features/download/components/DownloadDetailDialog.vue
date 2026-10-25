<script setup lang="ts">
import type { DownloadRecord } from '../types'

defineProps<{
  visible: boolean
  record: DownloadRecord | null
}>()

const emit = defineEmits<{ 'update:visible': [value: boolean] }>()
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="下载记录"
    width="560px"
    @update:model-value="emit('update:visible', $event)"
  >
    <dl v-if="record" class="detail">
      <dt>链接</dt>
      <dd class="break">{{ record.url }}</dd>
      <dt>作者 / 类型</dt>
      <dd>{{ record.author ?? '—' }} / {{ record.type_label ?? '—' }}</dd>
      <dt>日期 / 状态</dt>
      <dd>{{ record.date ?? '—' }} / {{ record.status_label ?? '—' }}</dd>
      <dt>已下载路径</dt>
      <dd class="break">{{ record.path ?? '—' }}</dd>
      <dt>解压码 / 提取码</dt>
      <dd>{{ record.unzip_code ?? '—' }} / {{ record.extraction_code ?? '—' }}</dd>
      <dt>备注</dt>
      <dd>{{ record.remark ?? '—' }}</dd>
    </dl>
  </el-dialog>
</template>

<style scoped>
.detail {
  display: grid;
  grid-template-columns: 96px 1fr;
  gap: 8px 12px;
  margin: 0;
  font-size: 12.5px;
}

.detail dt {
  color: var(--mute);
}

.detail dd {
  margin: 0;
  color: var(--ink-2);
}

.break {
  overflow-wrap: anywhere;
}
</style>
