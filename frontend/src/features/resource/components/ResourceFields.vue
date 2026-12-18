<script setup lang="ts">
import DateField from '@/components/DateField.vue'

import type { FormOption } from '../form'
import ResourceCoverField from './ResourceCoverField.vue'
import ResourceFilePathField from './ResourceFilePathField.vue'

withDefaults(
  defineProps<{
    typeOptions: FormOption[]
    authorOptions?: FormOption[]
    correctionOptions?: FormOption[]
    showAuthor?: boolean
    showCorrection?: boolean
    showFilePath?: boolean
    typeHint?: string
    fileHint?: string
    remarkRows?: number
  }>(),
  {
    authorOptions: () => [],
    correctionOptions: () => [],
    showAuthor: true,
    showCorrection: true,
    showFilePath: true,
    typeHint: '',
    fileHint: '',
    remarkRows: 3,
  },
)

const emit = defineEmits<{
  'type-change': []
  'file-picked': [value: string, kind: 'file' | 'dir']
  error: [message: string]
}>()

const title = defineModel<string>('title', { required: true })
const typeId = defineModel<number | null>('typeId', { default: null })
const alias = defineModel<string>('alias', { default: '' })
const authorId = defineModel<number | null>('authorId', { default: null })
const date = defineModel<string>('date', { default: '' })
const coverPath = defineModel<string>('coverPath', { default: '' })
const correctionId = defineModel<number | null>('correctionId', { default: null })
const filePath = defineModel<string>('filePath', { default: '' })
const remark = defineModel<string>('remark', { default: '' })

function onFilePicked(value: string, kind: 'file' | 'dir') {
  emit('file-picked', value, kind)
}
</script>

<template>
  <div class="form-grid">
    <el-form-item label="标题" required>
      <el-input data-test="title" v-model="title" placeholder="资源标题" clearable />
    </el-form-item>
    <el-form-item>
      <template #label>
        类型
        <span v-if="typeHint" class="lab-hint">{{ typeHint }}</span>
      </template>
      <el-select
        data-test="type"
        v-model="typeId"
        placeholder="选择类型"
        clearable
        filterable
        @change="emit('type-change')"
      >
        <el-option
          v-for="type in typeOptions"
          :key="type.id"
          :label="type.label"
          :value="type.id"
        />
      </el-select>
    </el-form-item>
    <el-form-item label="别名">
      <el-input data-test="alias" v-model="alias" placeholder="别名 / 原名" clearable />
    </el-form-item>
    <el-form-item v-if="showAuthor" label="作者">
      <el-select v-model="authorId" data-test="author" placeholder="选择作者" clearable filterable>
        <el-option
          v-for="author in authorOptions"
          :key="author.id"
          :label="author.label"
          :value="author.id"
        />
      </el-select>
    </el-form-item>
    <DateField v-model="date" label="日期" />
    <el-form-item label="封面路径">
      <ResourceCoverField
        v-model="coverPath"
        @clear-error="emit('error', '')"
        @error="emit('error', $event)"
      />
    </el-form-item>
    <el-form-item v-if="showCorrection" label="修正情况">
      <el-select v-model="correctionId" placeholder="选择修正情况" clearable>
        <el-option
          v-for="item in correctionOptions"
          :key="item.id"
          :label="item.label"
          :value="item.id"
        />
      </el-select>
    </el-form-item>
    <ResourceFilePathField
      v-if="showFilePath"
      v-model="filePath"
      :hint="fileHint"
      @picked="onFilePicked"
      @error="emit('error', $event)"
    />
  </div>

  <el-form-item label="备注">
    <el-input v-model="remark" type="textarea" :rows="remarkRows" placeholder="补充说明" />
  </el-form-item>
</template>
