<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { deleteAuthors, getAuthorDeletePreview } from '../api'
import type { AuthorDeletePreview, AuthorDeleteResult } from '../types'

const props = defineProps<{
  visible: boolean
  author: { id: number; name: string } | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  deleted: [result: AuthorDeleteResult]
}>()

const preview = ref<AuthorDeletePreview | null>(null)
const loading = ref(false)
const error = ref('')

const visible = computed({
  get: () => props.visible,
  set: (value: boolean) => emit('update:visible', value),
})

watch(
  () => [props.visible, props.author] as const,
  async () => {
    if (!props.visible || !props.author) return
    preview.value = null
    error.value = ''
    loading.value = true
    try {
      preview.value = await getAuthorDeletePreview(props.author.id)
    } catch (cause) {
      error.value = cause instanceof Error ? cause.message : String(cause)
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)

async function confirm() {
  if (!props.author) return
  loading.value = true
  error.value = ''
  try {
    const result = await deleteAuthors([props.author.id])
    visible.value = false
    emit('deleted', result)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <el-dialog v-model="visible" title="删除作者" width="520px">
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <template v-if="author">
      <p class="summary">
        删除作者「{{ author.name }}」？
        <span v-if="preview" class="dim">
          将删除 {{ preview.root_resources }} 条一级 / {{ preview.child_resources }} 条二级 /
          {{ preview.files }} 个文件，删除后不可恢复
        </span>
      </p>
      <ul v-if="preview" class="impact">
        <li>
          名下 {{ preview.root_resources }} 条一级资源及其
          {{ preview.child_resources }} 条二级资源、 扩展字段值一并删除；
        </li>
        <li>{{ preview.types }} 条作者类型关联一并删除；</li>
        <li>涉及资源的编号不再分配给其他资源。</li>
      </ul>
    </template>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="danger" :loading="loading" @click="confirm">确认删除</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.summary {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--ink);
}

.dim {
  color: var(--mute-2);
  font-size: 12px;
}

.impact {
  margin: 0;
  padding-left: 18px;
  font-size: 12.5px;
  line-height: 1.9;
  color: var(--ink-2);
}
</style>
