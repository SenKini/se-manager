<script setup lang="ts">
defineProps<{ count: number }>()

const emit = defineEmits<{
  (event: 'clear'): void
  (event: 'fill'): void
  (event: 'delete'): void
}>()
</script>

<template>
  <div class="batchbar">
    <span>已选 {{ count }} 项</span>
    <el-button link @click="emit('clear')">取消选择</el-button>
    <el-button
      size="small"
      type="primary"
      plain
      data-test="open-resource-batch"
      @click="emit('fill')"
    >
      批量填写
    </el-button>
    <el-button size="small" type="danger" plain data-test="batch-delete" @click="emit('delete')">
      批量删除
    </el-button>
    <span class="dim">只写入填写的字段，留空项保持原值</span>
  </div>
</template>
