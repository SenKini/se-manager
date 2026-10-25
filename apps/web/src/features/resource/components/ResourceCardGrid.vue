<script setup lang="ts">
import type { Resource } from '../types'

defineProps<{ items: Resource[] }>()
const emit = defineEmits<{ open: [id: number] }>()

function typeClass(key: string | null): string {
  return key ? `dot d-${key.toLowerCase()}` : 'dot'
}
</script>

<template>
  <div class="cards">
    <article v-for="item in items" :key="item.id" class="card" @click="emit('open', item.id)">
      <div class="cover">{{ item.title.slice(0, 1) }}</div>
      <div class="cbody">
        <p class="calias">{{ item.alias || '—' }}</p>
        <h3 class="ctitle">{{ item.title }}</h3>
        <p class="cmeta">
          <span :class="typeClass(item.type_key)"></span>
          {{ item.type_label ?? '未分类' }}
        </p>
        <p class="cmeta code">{{ item.code }}</p>
        <p class="cmeta">{{ item.date ?? '无日期' }}</p>
      </div>
    </article>
  </div>
</template>

<style scoped>
.card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
}

.card:hover {
  border-color: var(--line-strong);
  box-shadow: var(--shadow-md);
}

.cover {
  display: grid;
  place-items: center;
  height: 120px;
  font-family: var(--font-serif);
  font-size: 30px;
  color: var(--brass);
  background: var(--surface-3);
  border-bottom: 1px solid var(--line-soft);
}

.cbody {
  display: grid;
  gap: 4px;
  padding: 10px 12px 12px;
}

.calias {
  margin: 0;
  font-size: 11px;
  color: var(--mute-2);
}

.ctitle {
  display: -webkit-box;
  overflow: hidden;
  font-family: var(--font-serif);
  font-size: 13.5px;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.cmeta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  font-size: 11px;
  color: var(--mute);
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--mute-2);
}

.d-comic {
  background: var(--brass);
}

.d-doujin {
  background: var(--plum);
}

.d-anime {
  background: var(--patina);
}

.d-av {
  background: var(--clay);
}

.d-game {
  background: var(--slate);
}
</style>
