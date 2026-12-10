<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import type { DictNode } from '@/features/dictionary/types'
import { batchUpdateAuthors } from '../api'
import type { AuthorBatchFields } from '../types'

const props = defineProps<{
  visible: boolean
  ids: number[]
  types: DictNode[]
  statuses: DictNode[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  applied: [count: number]
}>()

const favoriteStatusId = ref<number | null>(null)
const typeIds = ref<number[]>([])
const deadline = ref('')
const saving = ref(false)
const error = ref('')

function reset() {
  favoriteStatusId.value = null
  typeIds.value = []
  deadline.value = ''
  error.value = ''
}

watch(
  () => props.visible,
  (visible) => {
    if (visible) reset()
  },
)

async function submit() {
  const fields: AuthorBatchFields = {}
  if (favoriteStatusId.value !== null) fields.favorite_status_id = favoriteStatusId.value
  if (typeIds.value.length > 0) fields.type_ids = typeIds.value
  if (deadline.value) fields.deadline = deadline.value
  if (Object.keys(fields).length === 0) {
    error.value = '请至少选择一个要填写的字段'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const result = await batchUpdateAuthors(props.ids, fields)
    const parts = ['已填写 ' + result.updated.length + ' 位作者']
    if (result.skipped.length) parts.push('跳过 ' + result.skipped.length + ' 位')
    ElMessage.success(parts.join('，'))
    emit('applied', result.updated.length)
    emit('update:visible', false)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="批量填写作者"
    width="520px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="lead">已选 {{ ids.length }} 位作者。留空的字段保持原值，只写入填写项。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" class="batch-form" @submit.prevent="submit">
      <el-form-item label="收藏状态">
        <el-select v-model="favoriteStatusId" placeholder="不修改" clearable>
          <el-option
            v-for="option in statuses"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="截至日期">
        <el-date-picker
          v-model="deadline"
          type="date"
          value-format="YYYY-MM-DD"
          placeholder="不修改"
        />
      </el-form-item>
      <el-form-item label="作者类型" class="wide">
        <el-select v-model="typeIds" multiple placeholder="不修改" clearable>
          <el-option
            v-for="option in types"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="saving" data-test="author-batch-save" @click="submit">
        写入选中作者
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.lead {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--mute);
}

.error {
  margin-bottom: 12px;
}

.batch-form {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 14px;
}

.wide {
  grid-column: 1 / -1;
}

.batch-form :deep(.el-select),
.batch-form :deep(.el-date-editor) {
  width: 100%;
}
</style>
