<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { describeError, useFormError } from '@/lib/formErrors'

import { createField, updateField } from '../api'
import type { FieldDefinition, FieldType, FieldUpdate } from '../types'

const props = defineProps<{
  visible: boolean
  field: FieldDefinition | null
  typeId: number
  typeLabel: string
}>()
const emit = defineEmits<{ 'update:visible': [value: boolean]; saved: [] }>()

const form = reactive({ key: '', label: '', type: 'text' as FieldType, sortOrder: 0 })
const submitting = ref(false)
const { message: error, set: setError, clear: clearError } = useFormError()

const editing = computed(() => props.field !== null)
const title = computed(() => (editing.value ? '编辑扩展字段' : '新增扩展字段'))

watch(
  () => props.visible,
  (open) => {
    if (!open) return
    clearError()
    form.key = props.field?.key ?? ''
    form.label = props.field?.label ?? ''
    form.type = props.field?.type ?? 'text'
    form.sortOrder = props.field?.sort_order ?? 0
  },
)

function close() {
  emit('update:visible', false)
}

function updatePayload(): FieldUpdate {
  return {
    key: form.key.trim(),
    label: form.label.trim(),
    type: form.type,
    sort_order: Number(form.sortOrder) || 0,
  }
}

/** 用户一改输入，上一条报错就该消失（R-022）。 */
watch(form, clearError, { deep: true })

async function submit() {
  if (submitting.value) return
  clearError()
  if (!form.key.trim()) {
    setError('key 不能为空')
    return
  }
  if (!form.label.trim()) {
    setError('标签不能为空')
    return
  }
  submitting.value = true
  try {
    if (editing.value && props.field) {
      await updateField(props.field.id, updatePayload())
    } else {
      await createField({
        type_id: props.typeId,
        key: form.key.trim(),
        label: form.label.trim(),
        type: form.type,
        sort_order: Number(form.sortOrder) || 0,
      })
    }
    ElMessage.success('已保存')
    emit('saved')
    close()
  } catch (cause) {
    setError(fieldError(cause))
  } finally {
    submitting.value = false
  }
}

/** 字段删除被占用时后端会带 conflicts 明细，拼到主文案后面一起显示。 */
function fieldError(cause: unknown): string {
  const details = (cause as { details?: unknown }).details
  const conflicts = (details as { conflicts?: { resource_code: string; value: string }[] })
    ?.conflicts
  if (!conflicts?.length) return describeError(cause)
  const lines = conflicts
    .slice(0, 5)
    .map((item) => item.resource_code + '：' + item.value)
    .join('、')
  return `${describeError(cause)}（${lines}）`
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="title"
    width="460px"
    @update:model-value="emit('update:visible', $event)"
  >
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item label="所属资源类型">
        <el-input :model-value="typeLabel" readonly />
      </el-form-item>
      <el-form-item label="key" required>
        <el-input v-model="form.key" data-test="field-key" placeholder="字母、数字、下划线" />
      </el-form-item>
      <el-form-item label="标签" required>
        <el-input v-model="form.label" data-test="field-label" />
      </el-form-item>
      <el-form-item label="类型">
        <el-select v-model="form.type" data-test="field-type">
          <el-option label="文本" value="text" />
          <el-option label="日期" value="date" />
          <el-option label="数字" value="number" />
        </el-select>
      </el-form-item>
      <el-form-item label="排序">
        <el-input-number v-model="form.sortOrder" :min="0" :max="10000" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>
