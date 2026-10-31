<script setup lang="ts">
import { ref } from 'vue'

import SelectAllBanner from '@/components/SelectAllBanner.vue'

import ResourceCoverBatchDialog from './ResourceCoverBatchDialog.vue'

/** 资源列表的批量操作条：勾选条 + 批量填写 / 批量分配封面 / 批量删除。 */
defineProps<{ ids: number[]; total: number; all: boolean; loading?: boolean }>()

const emit = defineEmits<{
  (event: 'select-all'): void
  (event: 'clear'): void
  (event: 'fill'): void
  (event: 'delete'): void
  (event: 'applied'): void
}>()

const coverVisible = ref(false)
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
      @click="emit('fill')"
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
    <el-button size="small" type="danger" plain data-test="batch-delete" @click="emit('delete')">
      批量删除
    </el-button>
    <span class="dim">只写入填写的字段，留空项保持原值</span>
    <ResourceCoverBatchDialog
      v-model:visible="coverVisible"
      :ids="ids"
      @applied="emit('applied')"
    />
  </div>
</template>
