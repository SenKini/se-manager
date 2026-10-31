<script setup lang="ts">
import type { DictNode } from '@/features/dictionary/types'

const keyword = defineModel<string>('keyword', { required: true })
const statusId = defineModel<number | null>('statusId', { required: true })
const typeId = defineModel<number | null>('typeId', { required: true })
const dateRange = defineModel<[string, string] | null>('dateRange', { required: true })

defineProps<{
  types: DictNode[]
  statuses: DictNode[]
}>()

const emit = defineEmits<{ (event: 'reset'): void }>()
</script>

<template>
  <section class="filters">
    <el-input v-model="keyword" class="search" placeholder="搜索链接或作者" clearable />
    <el-select v-model="statusId" style="width: 150px" placeholder="全部状态" clearable>
      <el-option
        v-for="status in statuses"
        :key="status.id"
        :label="status.label"
        :value="status.id"
      />
    </el-select>
    <el-select v-model="typeId" style="width: 140px" placeholder="全部类型" clearable>
      <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
    </el-select>
    <el-date-picker
      v-model="dateRange"
      type="daterange"
      value-format="YYYY-MM-DD"
      start-placeholder="起始日期"
      end-placeholder="结束日期"
      style="width: 240px"
    />
    <el-button link type="primary" @click="emit('reset')">重置</el-button>
    <span class="fright hint">点击表头排序</span>
  </section>
</template>
