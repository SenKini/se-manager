<script setup lang="ts">
import { RouterLink } from 'vue-router'

interface NavItem {
  label: string
  to?: string
}

const navItems: NavItem[] = [
  { label: '资源', to: '/resources' },
  { label: '归档' },
  { label: '下载记录' },
  { label: '作者' },
  { label: '目录配置' },
  { label: '对账' },
  { label: '字典' },
  { label: '字段' },
  { label: '日志', to: '/logs' },
]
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
      <nav class="nav">
        <template v-for="item in navItems" :key="item.label">
          <RouterLink v-if="item.to" class="nv" :to="item.to">{{ item.label }}</RouterLink>
          <span v-else class="nv dis">{{ item.label }}</span>
        </template>
      </nav>
    </aside>
    <main class="main">
      <slot />
    </main>
  </div>
</template>
