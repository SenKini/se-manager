<script setup lang="ts">
/** 列表页顶部的错误/提示条，下载记录与作者列表共用。 */
defineProps<{ error?: string; notice?: string }>()
</script>

<template>
  <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
  <el-alert
    v-if="notice"
    class="notice"
    :title="notice"
    type="warning"
    :closable="false"
    show-icon
  />
</template>
