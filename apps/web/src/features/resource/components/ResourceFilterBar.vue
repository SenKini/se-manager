<script setup lang="ts">
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'

const keyword = defineModel<string>('keyword', { required: true })
/** 类型与作者按需出现：列表页用分类 tab 取代类型下拉，二级页没有作者搜索。 */
const typeId = defineModel<number | null>('typeId', { default: null })
const authorId = defineModel<number | null>('authorId', { default: null })
const correctionId = defineModel<number | null>('correctionId', { required: true })
const dateRange = defineModel<[string, string] | null>('dateRange', { required: true })

withDefaults(
  defineProps<{
    types?: DictNode[]
    corrections: DictNode[]
    authors: AuthorOption[]
    /** 资源分类由 tab 承担时不必再放一个类型下拉。 */
    showType?: boolean
    /** 二级资源页没有作者搜索。 */
    showAuthor?: boolean
  }>(),
  { types: () => [], showType: true, showAuthor: true },
)

const emit = defineEmits<{ (event: 'reset'): void }>()
</script>

<template>
  <section class="filters">
    <el-input v-model="keyword" class="search" placeholder="搜索标题 / 别名 / 编号" clearable />
    <el-select
      v-if="showType"
      v-model="typeId"
      data-test="filter-type"
      style="width: 128px"
      placeholder="全部类型"
      clearable
    >
      <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
    </el-select>
    <el-select
      v-if="showAuthor"
      v-model="authorId"
      data-test="filter-author"
      style="width: 150px"
      placeholder="全部作者"
      filterable
      clearable
    >
      <el-option
        v-for="author in authors"
        :key="author.id"
        :label="author.name"
        :value="author.id"
      />
    </el-select>
    <el-select
      v-model="correctionId"
      data-test="filter-correction"
      style="width: 130px"
      placeholder="全部修正"
      clearable
    >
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
