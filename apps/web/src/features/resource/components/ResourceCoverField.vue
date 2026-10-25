<script setup lang="ts">
import { ref } from 'vue'

import { pickFile } from '../api'

const props = defineProps<{ modelValue: string }>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  'clear-error': []
  error: [message: string]
}>()

const picking = ref(false)

/** 调后端原生文件对话框；取消或失败都不改动当前值。 */
async function pick() {
  if (picking.value) return
  picking.value = true
  emit('clear-error')
  try {
    const selected = await pickFile({
      title: '选择封面图片',
      filterLabel: '图片',
      filterPattern: '*.png;*.jpg;*.jpeg;*.webp;*.bmp',
    })
    if (selected) emit('update:modelValue', selected)
  } catch (cause) {
    emit('error', cause instanceof Error ? cause.message : String(cause))
  } finally {
    picking.value = false
  }
}
</script>

<template>
  <el-input
    :model-value="props.modelValue"
    data-test="cover"
    placeholder="点「选择文件」或直接填写路径"
    clearable
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #append>
      <el-button data-test="pick-cover" :loading="picking" @click="pick">选择文件</el-button>
    </template>
  </el-input>
</template>
