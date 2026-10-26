<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import { clearFilters } from '@/lib/listFilters'

function onSelect() {
  clearFilters()
}

interface NavItem {
  label: string
  to?: string
}

const navItems: NavItem[] = [
  { label: '资源', to: '/resources' },
  { label: '导入', to: '/import' },
  { label: '归档', to: '/archive' },
  { label: '下载记录', to: '/downloads' },
  { label: '作者', to: '/authors' },
  { label: '目录配置', to: '/configs' },
  { label: '对账', to: '/reconcile' },
  { label: '字典', to: '/dictionaries' },
  { label: '字段', to: '/fields' },
  { label: '日志', to: '/logs' },
]

const route = useRoute()
const activePath = computed(() => {
  const item = navItems.find((entry) => entry.to && route.path.startsWith(entry.to))
  return item?.to ?? route.path
})
</script>

<template>
  <div class="app">
    <aside class="rail">
      <div class="brand">
        <span class="mark">库</span>
        <div>
          <b>资源管理器</b>
          <small>本地单机 · SQLite</small>
        </div>
      </div>
      <el-menu class="nav" :default-active="activePath" router @select="onSelect">
        <el-menu-item
          v-for="item in navItems"
          :key="item.label"
          :index="item.to ?? item.label"
          :disabled="!item.to"
        >
          {{ item.label }}
        </el-menu-item>
      </el-menu>
    </aside>
    <main class="main">
      <slot />
    </main>
  </div>
</template>
