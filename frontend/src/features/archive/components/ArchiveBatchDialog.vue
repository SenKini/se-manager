<script setup lang="ts">
import { ref, watch } from 'vue'

import type { ArchiveFillFields, DictOption } from '../types'

const props = defineProps<{
  visible: boolean
  count: number
  typeOptions: DictOption[]
  authorOptions: DictOption[]
  correctionOptions: DictOption[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  apply: [fields: ArchiveFillFields]
}>()

const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const correctionId = ref<number | null>(null)
const date = ref('')
const remark = ref('')
const error = ref('')

function reset() {
  typeId.value = null
  authorId.value = null
  correctionId.value = null
  date.value = ''
  remark.value = ''
  error.value = ''
}

watch(
  () => props.visible,
  (visible) => {
    if (visible) reset()
  },
)

function apply() {
  const fields: ArchiveFillFields = {}
  if (typeId.value !== null) fields.type_id = typeId.value
  if (authorId.value !== null) fields.author_id = authorId.value
  if (correctionId.value !== null) fields.correction_id = correctionId.value
  if (date.value) fields.date = date.value
  if (remark.value.trim()) fields.remark = remark.value.trim()
  if (Object.keys(fields).length === 0) {
    error.value = '请至少选择一个要填写的字段'
    return
  }
  emit('apply', fields)
  emit('update:visible', false)
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="批量填写归档条目"
    width="560px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="lead">已选 {{ count }} 条。留空的字段保持原值，只写入填写项。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" class="batch-form" @submit.prevent="apply">
      <el-form-item label="类型">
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
            :label="option.label"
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
      <el-form-item label="备注" class="wide">
        <el-input v-model="remark" type="textarea" :rows="3" placeholder="不修改" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" data-test="archive-batch-apply" @click="apply">
        应用到选中条目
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
