<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BATCH_SIZE, runChunks } from '@/lib/chunk'

import { deleteResources } from '../api'
import type { DeleteResult, ResourceDeleteSummary } from '../types'

const props = defineProps<{ visible: boolean; ids: number[] }>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  deleted: [result: ResourceDeleteSummary]
}>()

const visible = computed({
  get: () => props.visible,
  set: (value: boolean) => emit('update:visible', value),
})

const running = ref(false)
const error = ref('')
const summary = ref<ResourceDeleteSummary | null>(null)

watch(
  () => props.visible,
  (open) => {
    if (!open) return
    error.value = ''
    summary.value = null
  },
)

function merge(results: DeleteResult[]): ResourceDeleteSummary {
  const merged: ResourceDeleteSummary = {
    deleted: 0,
    cascaded: 0,
    files: 0,
    filesSkipped: [],
    skipped: [],
  }
  for (const item of results) {
    merged.deleted += item.deleted.length
    merged.cascaded += item.cascaded.length
    merged.files += item.files_deleted.length
    merged.filesSkipped.push(...item.files_skipped)
    merged.skipped.push(...item.skipped)
  }
  return merged
}

async function confirm() {
  running.value = true
  error.value = ''
  try {
    const results = await runChunks(props.ids, BATCH_SIZE, (batch) => deleteResources(batch))
    summary.value = merge(results)
    emit('deleted', summary.value)
    if (summary.value.skipped.length === 0) visible.value = false
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    running.value = false
  }
}
</script>

<template>
  <el-dialog v-model="visible" title="批量删除资源" width="560px">
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <p class="summary">将删除 {{ ids.length }} 条一级资源及其二级与数据目录内文件，不可恢复。</p>
    <ul v-if="summary" class="result">
      <li>
        已删除 {{ summary.deleted }} 条一级、{{ summary.cascaded }} 条二级、{{
          summary.files
        }}
        个文件
      </li>
      <li v-for="item in summary.filesSkipped" :key="item.path" class="dim">
        跳过文件 {{ item.path }}：{{ item.reason }}
      </li>
      <li v-for="item in summary.skipped" :key="item.id" class="dim">
        跳过 {{ item.id }}：{{ item.reason }}
      </li>
    </ul>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="danger" :loading="running" data-test="confirm-batch-delete" @click="confirm">
        确认删除
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.summary {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--ink);
}

.result {
  margin: 0;
  padding-left: 18px;
  font-size: 12.5px;
  line-height: 1.9;
  color: var(--ink-2);
}

.dim {
  color: var(--mute-2);
}
</style>
