<script setup lang="ts">
/** 列表页页头：标题 + 副标题（`sub` 插槽）+ 操作区（默认插槽），四个列表共用。 */
defineProps<{ title: string }>()
</script>

<template>
  <header class="top">
    <div class="titles">
      <h1>{{ title }}</h1>
      <p class="sub"><slot name="sub" /></p>
    </div>
    <div class="acts"><slot /></div>
  </header>
</template>
