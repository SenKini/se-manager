<script setup lang="ts">
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'

const keyword = defineModel<string>('keyword', { required: true })
const typeId = defineModel<number | null>('typeId', { required: true })
const authorId = defineModel<number | null>('authorId', { required: true })
const correctionId = defineModel<number | null>('correctionId', { required: true })
const dateRange = defineModel<[string, string] | null>('dateRange', { required: true })

defineProps<{
  types: DictNode[]
  corrections: DictNode[]
  authors: AuthorOption[]
}>()

const emit = defineEmits<{ (event: 'reset'): void }>()
</script>

<template>
  <section class="filters">
    <el-input v-model="keyword" class="search" placeholder="搜索标题 / 别名 / 编号" clearable />
    <el-select v-model="typeId" style="width: 128px" placeholder="全部类型" clearable>
      <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
    </el-select>
    <el-select v-model="authorId" style="width: 150px" placeholder="全部作者" filterable clearable>
      <el-option
        v-for="author in authors"
        :key="author.id"
        :label="author.name"
        :value="author.id"
      />
    </el-select>
    <el-select v-model="correctionId" style="width: 130px" placeholder="全部修正" clearable>
      <el-option v-for="item in corrections" :key="item.id" :label="item.label" :value="item.id" />
    </el-select>
    <el-date-picker
      v-model="dateRange"
      type="daterange"
      value-format="YYYY-MM-DD"
      start-placeholder="起始日期"
      end-placeholder="结束日期"
      style="width: 240px"
      range-separator="-"
    />
    <el-button link type="primary" @click="emit('reset')">重置</el-button>
    <div class="fright">
      <slot name="right" />
    </div>
  </section>
</template>
