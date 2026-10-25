<script setup lang="ts">
import { computed } from 'vue'

import type { FieldDefinition } from '@/features/field/types'

const props = defineProps<{ field: FieldDefinition; modelValue: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const numberValue = computed<number | undefined>(() => {
  if (props.modelValue === '') return undefined
  const parsed = Number(props.modelValue)
  return Number.isFinite(parsed) ? parsed : undefined
})

function setText(value: string) {
  emit('update:modelValue', value)
}

function setNumber(value: number | null | undefined) {
  emit('update:modelValue', value === null || value === undefined ? '' : String(value))
}

function setDate(value: string | null) {
  emit('update:modelValue', value ?? '')
}
</script>

<template>
  <el-date-picker
    v-if="field.type === 'date'"
    :model-value="modelValue"
    type="date"
    value-format="YYYY-MM-DD"
    placeholder="选择日期"
    style="width: 100%"
    @update:model-value="setDate"
  />
  <el-input-number
    v-else-if="field.type === 'number'"
    :model-value="numberValue"
    controls-position="right"
    style="width: 100%"
    @update:model-value="setNumber"
  />
  <el-input
    v-else
    :model-value="modelValue"
    placeholder="文本"
    clearable
    @update:model-value="setText"
  />
</template>
