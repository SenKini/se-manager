<script setup lang="ts">
import { ref } from 'vue'

import { pickDirectory, pickFile } from '../api'

defineProps<{
  modelValue: string
  hint?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  error: [message: string]
}>()

const pickingFile = ref(false)
const pickingDir = ref(false)

async function chooseFile() {
  if (pickingFile.value) return
  pickingFile.value = true
  try {
    const selected = await pickFile({ title: '选择资源文件' })
    if (selected) emit('update:modelValue', selected)
  } catch (cause) {
    emit('error', cause instanceof Error ? cause.message : String(cause))
  } finally {
    pickingFile.value = false
  }
}

async function chooseDir() {
  if (pickingDir.value) return
  pickingDir.value = true
  try {
    const selected = await pickDirectory('选择资源目录')
    if (selected) emit('update:modelValue', selected)
  } catch (cause) {
    emit('error', cause instanceof Error ? cause.message : String(cause))
  } finally {
    pickingDir.value = false
  }
}
</script>

<template>
  <el-form-item>
    <template #label>
      文件路径
      <span v-if="hint" class="lab-hint">{{ hint }}</span>
    </template>
    <el-input
      :model-value="modelValue"
      data-test="file-path"
      placeholder="点「选择文件 / 选择目录」或直接填写路径，可留空"
      clearable
      @update:model-value="emit('update:modelValue', $event)"
    >
      <template #append>
        <el-button data-test="pick-file" :loading="pickingFile" @click="chooseFile">
          选择文件
        </el-button>
        <el-button data-test="pick-dir" :loading="pickingDir" @click="chooseDir">
          选择目录
        </el-button>
      </template>
    </el-input>
  </el-form-item>
</template>
