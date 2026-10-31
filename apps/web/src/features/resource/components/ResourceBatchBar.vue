<script setup lang="ts">
import { ref } from 'vue'

import SelectAllBanner from '@/components/SelectAllBanner.vue'

import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import ResourceBatchDeleteDialog from './ResourceBatchDeleteDialog.vue'
import ResourceBatchDialog from './ResourceBatchDialog.vue'
import ResourceCoverBatchDialog from './ResourceCoverBatchDialog.vue'

/** 资源列表的批量操作区：勾选条 + 批量填写 / 批量分配封面 / 批量删除，对话框由它自己托管。 */
withDefaults(
  defineProps<{
    ids: number[]
    total: number
    all: boolean
    loading?: boolean
    typeOptions?: DictNode[]
    authorOptions?: AuthorOption[]
    correctionOptions?: DictNode[]
    /** 二级资源页的类型跟随分类 tab，批量填写里不再给类型选择。 */
    showType?: boolean
  }>(),
  {
    loading: false,
    typeOptions: () => [],
    authorOptions: () => [],
    correctionOptions: () => [],
    showType: true,
  },
)

const emit = defineEmits<{
  (event: 'select-all'): void
  (event: 'clear'): void
  (event: 'applied'): void
}>()

const fillVisible = ref(false)
const coverVisible = ref(false)
const deleteVisible = ref(false)
</script>

<template>
  <div class="batchbar">
    <SelectAllBanner
      :selected="ids.length"
      :total="total"
      :all="all"
      :loading="loading"
      @select-all="emit('select-all')"
      @clear="emit('clear')"
    />
    <el-button v-if="!all" link @click="emit('clear')">取消选择</el-button>
    <el-button
      size="small"
      type="primary"
      plain
      data-test="open-resource-batch"
      @click="fillVisible = true"
    >
      批量填写
    </el-button>
    <el-button
      size="small"
      type="primary"
      plain
      data-test="open-cover-batch"
      @click="coverVisible = true"
    >
      批量分配封面
    </el-button>
    <el-button
      size="small"
      type="danger"
      plain
      data-test="batch-delete"
      @click="deleteVisible = true"
    >
      批量删除
    </el-button>
    <span class="dim">只写入填写的字段，留空项保持原值</span>

    <ResourceBatchDialog
      v-model:visible="fillVisible"
      :ids="ids"
      :type-options="typeOptions"
      :author-options="authorOptions"
      :correction-options="correctionOptions"
      :show-type="showType"
      @applied="emit('applied')"
    />
    <ResourceCoverBatchDialog
      v-model:visible="coverVisible"
      :ids="ids"
      @applied="emit('applied')"
    />
    <ResourceBatchDeleteDialog
      v-model:visible="deleteVisible"
      :ids="ids"
      @deleted="emit('applied')"
    />
  </div>
</template>
