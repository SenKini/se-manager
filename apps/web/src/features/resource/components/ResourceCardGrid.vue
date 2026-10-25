<script setup lang="ts">
import type { Resource } from '../types'

defineProps<{ items: Resource[] }>()
const emit = defineEmits<{ open: [id: number] }>()

const DOT_CLASS: Record<string, string> = {
  COMIC: 'd-comic',
  DOUJIN: 'd-doujin',
  ANIME: 'd-anime',
  AV: 'd-av',
  GAME: 'd-game',
}
</script>

<template>
  <div class="cards">
    <el-card
      v-for="item in items"
      :key="item.id"
      class="card"
      shadow="never"
      @click="emit('open', item.id)"
    >
      <div class="cover">{{ item.title.slice(0, 1) }}</div>
      <div class="calias">{{ item.type_label ?? '未分类' }}</div>
      <div class="ctitle">{{ item.title }}</div>
      <div class="cmeta">
        <span class="dot" :class="DOT_CLASS[item.type_key ?? '']" />
        <span>{{ item.author_name ?? '未知作者' }}</span>
      </div>
      <div class="cfoot">
        <span class="code">{{ item.code }}</span>
        <span class="dt">{{ item.date ?? '—' }}</span>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.cards {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  align-content: start;
  gap: 16px;
  padding: 16px 24px;
  overflow: auto;
}

.card {
  align-self: start;
}

.card {
  padding: 0;
  border-color: var(--line);
  background: var(--surface);
  cursor: pointer;
}

.card :deep(.el-card__body) {
  padding: 12px;
}

.card:hover {
  border-color: var(--line-strong);
  box-shadow: var(--shadow-sm);
}

.cover {
  display: grid;
  place-items: center;
  height: 104px;
  margin-bottom: 9px;
  font-family: var(--font-serif);
  font-size: 30px;
  color: var(--brass);
  background: var(--surface-3);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
}

.calias {
  font-size: 10px;
  letter-spacing: 0.08em;
  color: var(--mute-2);
  text-transform: uppercase;
}

.ctitle {
  margin: 3px 0 7px;
  font-family: var(--font-serif);
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.35;
}

.cmeta {
  display: flex;
  align-items: center;
  gap: 6px;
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
  background: var(--slate);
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
  background: var(--amber);
}

.cfoot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid var(--line-soft);
}
</style>
