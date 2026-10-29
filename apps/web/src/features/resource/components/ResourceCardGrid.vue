<script setup lang="ts">
import { ref } from 'vue'

import { coverUrl } from '../api'
import type { Resource } from '../types'

defineProps<{
  items: Resource[]
  /** 空态文案：一级与二级资源列表的空态提示不同，由页面决定。 */
  empty?: string
}>()
const emit = defineEmits<{ open: [id: number] }>()

const DEFAULT_EMPTY = '没有匹配的资源，调整筛选或点「重置」'

const DOT_CLASS: Record<string, string> = {
  COMIC: 'd-comic',
  DOUJIN: 'd-doujin',
  ANIME: 'd-anime',
  AV: 'd-av',
  GAME: 'd-game',
}

// 封面加载失败（文件被删/格式坏）就回退首字，不反复重试同一张图。
const failed = ref<Set<number>>(new Set())
const markFailed = (id: number) => {
  failed.value = new Set(failed.value).add(id)
}
const showCover = (item: Resource) => Boolean(item.cover_path) && !failed.value.has(item.id)
</script>

<template>
  <div v-if="items.length === 0" class="cards-empty">{{ empty ?? DEFAULT_EMPTY }}</div>
  <div v-else class="cards">
    <el-card
      v-for="item in items"
      :key="item.id"
      class="card"
      shadow="never"
      @click="emit('open', item.id)"
    >
      <div class="cover">
        <img
          v-if="showCover(item)"
          :src="coverUrl(item.id)"
          :alt="item.title"
          @error="markFailed(item.id)"
        />
        <template v-else>{{ item.title.slice(0, 1) }}</template>
      </div>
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
  /* 固定卡片高度：封面 + 两行标题 + 作者/页脚，避免卡片随行数被拉伸 */
  --card-h: 336px;
  --cover-h: 184px;
  display: grid;
  flex: 1;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  grid-auto-rows: var(--card-h);
  align-content: start;
  gap: 18px;
  min-height: 0;
  padding: 18px 24px;
  overflow: auto;
}

.card {
  display: flex;
  flex-direction: column;
  height: var(--card-h);
  padding: 0;
  overflow: hidden;
  border-color: var(--line);
  background: var(--surface);
  cursor: pointer;
}

.card :deep(.el-card__body) {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  padding: 12px;
}

.card:hover {
  border-color: var(--line-strong);
  box-shadow: var(--shadow-sm);
}

/* 封面框高度写死并裁切：图片绝对定位，竖图/超长图也不会把卡片撑变形 */
.cover {
  position: relative;
  display: grid;
  flex: none;
  place-items: center;
  height: var(--cover-h);
  margin-bottom: 10px;
  overflow: hidden;
  font-family: var(--font-serif);
  font-size: 32px;
  color: var(--brass);
  background: var(--surface-3);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
}

.cover img {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cards-empty {
  flex: 1;
  padding: 48px 24px;
  font-size: 13px;
  color: var(--mute-2);
  text-align: center;
}

.calias {
  overflow: hidden;
  font-size: 10px;
  letter-spacing: 0.08em;
  color: var(--mute-2);
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}

.ctitle {
  display: -webkit-box;
  overflow: hidden;
  margin: 3px 0 8px;
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
  line-height: 1.35;
  word-break: break-word;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}

.cmeta {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  font-size: 11px;
  color: var(--mute);
}

.cmeta span:last-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dot {
  flex: none;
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
  flex: none;
  align-items: center;
  justify-content: space-between;
  margin-top: auto;
  padding-top: 9px;
  border-top: 1px solid var(--line-soft);
}
</style>
