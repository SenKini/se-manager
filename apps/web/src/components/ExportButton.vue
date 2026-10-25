<script setup lang="ts">
import { triggerDownload } from '@/api/download'

const props = defineProps<{ path: string }>()

function run() {
  triggerDownload(props.path)
}
</script>

<template>
  <el-button data-test="export" @click="run">导出</el-button>
</template>
