<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import { batchUpdateResources } from '../api'
import type { ResourceBatchFields } from '../types'

const props = withDefaults(
  defineProps<{
    visible: boolean
    ids: number[]
    typeOptions: DictNode[]
    authorOptions: AuthorOption[]
    correctionOptions: DictNode[]
    showType?: boolean
  }>(),
  { showType: true },
)

const emit = defineEmits<{
  'update:visible': [value: boolean]
  applied: [count: number]
}>()

const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const correctionId = ref<number | null>(null)
const date = ref('')
const saving = ref(false)
const error = ref('')

function reset() {
  typeId.value = null
  authorId.value = null
  correctionId.value = null
  date.value = ''
  error.value = ''
}

watch(
  () => props.visible,
  (visible) => {
    if (visible) reset()
  },
)

async function submit() {
  const fields: ResourceBatchFields = {}
  if (typeId.value !== null) fields.type_id = typeId.value
  if (authorId.value !== null) fields.author_id = authorId.value
  if (correctionId.value !== null) fields.correction_id = correctionId.value
  if (date.value) fields.date = date.value
  if (Object.keys(fields).length === 0) {
    error.value = '请至少选择一个要填写的字段'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const result = await batchUpdateResources(props.ids, fields)
    const parts = ['已填写 ' + result.updated.length + ' 条资源']
    if (result.skipped.length) parts.push('跳过 ' + result.skipped.length + ' 条')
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
    title="批量填写资源"
    width="520px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="lead">已选 {{ ids.length }} 条资源。留空的字段保持原值，只写入填写项。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" class="batch-form" @submit.prevent="submit">
      <el-form-item v-if="showType !== false" label="类型">
        <el-select v-model="typeId" placeholder="不修改" clearable>
          <el-option
            v-for="option in typeOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="作者">
        <el-select v-model="authorId" placeholder="不修改" filterable clearable>
          <el-option
            v-for="option in authorOptions"
            :key="option.id"
            :label="option.name"
            :value="option.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="修正情况">
        <el-select v-model="correctionId" placeholder="不修改" clearable>
          <el-option
            v-for="option in correctionOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="日期">
        <el-date-picker v-model="date" type="date" value-format="YYYY-MM-DD" placeholder="不修改" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="saving" data-test="batch-fill-save" @click="submit">
        写入选中资源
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

.batch-form :deep(.el-select),
.batch-form :deep(.el-date-editor) {
  width: 100%;
}
</style>
