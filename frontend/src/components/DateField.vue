<script setup lang="ts">
import { computed } from 'vue'

import { dateIssue } from '@/lib/date'

/** 日期输入：只能点选，不能手敲（手敲的非法串会被 Element Plus 回写成 null，R-018）。 */
const date = defineModel<string>({ default: '' })

const props = withDefaults(defineProps<{ label?: string; placeholder?: string }>(), {
  label: '日期',
  placeholder: '选择日期',
})

const issue = computed(() => dateIssue(date.value))
</script>

<template>
  <el-form-item :label="props.label" :error="issue ?? undefined">
    <el-date-picker
      v-model="date"
      type="date"
      value-format="YYYY-MM-DD"
      :editable="false"
      :placeholder="props.placeholder"
      style="width: 100%"
    />
  </el-form-item>
</template>
