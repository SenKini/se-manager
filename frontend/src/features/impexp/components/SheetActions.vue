<script setup lang="ts">
import { ref } from 'vue'

import { triggerDownload } from '@/api/download'

import { exportPath, templatePath } from '../api'
import SheetImportDialog from './SheetImportDialog.vue'
import type { ExportFilters, ImportKind } from '../types'

const props = defineProps<{
  kind: ImportKind
  /** 导出用当前筛选条件：导出的是页面上看到的这批记录。 */
  filters?: ExportFilters
  exportDisabled?: boolean
}>()

const emit = defineEmits<{ imported: [] }>()

const importVisible = ref(false)

/** 模板、导入、导出共用一个下拉按钮：每张表的页头都只有这一个入口。 */
function onCommand(command: 'template' | 'import' | 'export') {
  if (command === 'template') triggerDownload(templatePath(props.kind))
  else if (command === 'import') importVisible.value = true
  else triggerDownload(exportPath(props.kind, props.filters))
}
</script>

<template>
  <el-dropdown trigger="click" @command="onCommand">
    <el-button data-test="sheet-menu">清单<span class="caret" /></el-button>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item command="template" data-test="sheet-template">
          下载模板
        </el-dropdown-item>
        <el-dropdown-item command="import" data-test="sheet-import">导入清单</el-dropdown-item>
        <el-dropdown-item command="export" data-test="sheet-export" :disabled="exportDisabled">
          导出清单
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>

  <SheetImportDialog v-model:visible="importVisible" :kind="kind" @imported="emit('imported')" />
</template>
