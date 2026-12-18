<script setup lang="ts">
import { ref } from 'vue'

import { pickDirectory, pickFile } from '../api'

defineProps<{
  modelValue: string
  hint?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  picked: [value: string, kind: 'file' | 'dir']
  error: [message: string]
}>()

const picking = ref(false)

/** 文件与目录共用同一个入口：下拉里选一种，避免输入框尾部并排两个按钮。 */
async function choose(kind: 'file' | 'dir') {
  if (picking.value) return
  picking.value = true
  try {
    const selected =
      kind === 'file'
        ? await pickFile({ title: '选择资源文件' })
        : await pickDirectory('选择资源目录')
    if (selected) {
      emit('update:modelValue', selected)
      emit('picked', selected, kind)
    }
  } catch (cause) {
    emit('error', cause instanceof Error ? cause.message : String(cause))
  } finally {
    picking.value = false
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
      placeholder="点「选择路径」或直接填写，可留空"
      clearable
      @update:model-value="emit('update:modelValue', $event)"
    >
      <template #append>
        <el-dropdown trigger="click" @command="choose">
          <el-button data-test="pick-path" :loading="picking">选择路径</el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="file" data-test="pick-file">选择文件</el-dropdown-item>
              <el-dropdown-item command="dir" data-test="pick-dir">选择目录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </template>
    </el-input>
  </el-form-item>
</template>
