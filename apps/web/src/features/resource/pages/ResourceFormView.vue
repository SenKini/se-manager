<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'

import { createResource, getResource, listResourceTypes, updateResource } from '../api'
import ExtraFieldSection from '../components/ExtraFieldSection.vue'
import type { ResourceInput, ResourceTypeOption } from '../types'

const route = useRoute()
const router = useRouter()

const resourceId = computed(() => {
  const raw = route.params.id
  const text = Array.isArray(raw) ? raw[0] : raw
  return text ? Number(text) : null
})

const form = reactive({
  title: '',
  typeId: null as number | null,
  authorId: null as number | null,
  alias: '',
  date: '',
  filePath: '',
  coverPath: '',
  remark: '',
})
const code = ref('')
const authorName = ref('')
const types = ref<ResourceTypeOption[]>([])
const submitting = ref(false)
const error = ref('')

const canSubmit = computed(() => form.title.trim().length > 0 && !submitting.value)

async function loadTypes(): Promise<void> {
  types.value = await listResourceTypes()
}

async function loadExisting(): Promise<void> {
  if (resourceId.value === null) return
  const resource = await getResource(resourceId.value)
  code.value = resource.code
  authorName.value = resource.author_name ?? ''
  form.title = resource.title
  form.typeId = resource.type_id
  form.authorId = resource.author_id
  form.alias = resource.alias ?? ''
  form.date = resource.date ?? ''
  form.filePath = resource.file_path ?? ''
  form.coverPath = resource.cover_path ?? ''
  form.remark = resource.remark ?? ''
}

async function save(): Promise<void> {
  if (!canSubmit.value) {
    return
  }
  submitting.value = true
  error.value = ''
  const payload: ResourceInput = {
    title: form.title.trim(),
    type_id: form.typeId,
    alias: form.alias.trim() || null,
    date: form.date || null,
    file_path: form.filePath.trim() || null,
    cover_path: form.coverPath.trim() || null,
    remark: form.remark.trim() || null,
  }
  try {
    if (resourceId.value === null) {
      await createResource(payload)
    } else {
      await updateResource(resourceId.value, payload)
    }
    await router.push({ name: 'resources' })
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    await loadTypes()
    await loadExisting()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>{{ resourceId === null ? '新增资源' : '编辑资源' }}</h1>
        <p class="sub">编号由系统按类型前缀分配，删除后不回收</p>
      </div>
      <div class="acts">
        <RouterLink class="btn" to="/resources">返回列表</RouterLink>
      </div>
    </header>

    <div class="content form-content">
      <form class="card-form" @submit.prevent="save">
        <div class="codestrip">
          <span class="lab">资源编号</span>
          <input class="inp pcode" data-test="code" :value="code || '保存后自动分配'" readonly />
        </div>

        <p v-if="error" class="error">{{ error }}</p>

        <div class="grid2">
          <label class="field">
            <span class="lab">标题 <i class="req">*</i></span>
            <input v-model="form.title" class="inp" data-test="title" required />
          </label>
          <label class="field">
            <span class="lab">资源类型</span>
            <select v-model="form.typeId" class="inp" data-test="type">
              <option :value="null">未分类（OTHER）</option>
              <option v-for="type in types" :key="type.id" :value="type.id">
                {{ type.label }}
              </option>
            </select>
          </label>
          <label class="field">
            <span class="lab">别名</span>
            <input v-model="form.alias" class="inp" />
          </label>
          <label class="field">
            <span class="lab">作者</span>
            <select v-model="form.authorId" class="inp" disabled title="作者模块在 M6 接入">
              <option :value="null">{{ authorName || '作者模块在 M6 接入' }}</option>
            </select>
          </label>
          <label class="field">
            <span class="lab">日期</span>
            <input v-model="form.date" class="inp" type="date" />
          </label>
          <label class="field">
            <span class="lab">封面路径</span>
            <input v-model="form.coverPath" class="inp" placeholder="可留空" />
          </label>
        </div>

        <label class="field">
          <span class="lab">文件路径</span>
          <input
            v-model="form.filePath"
            class="inp"
            placeholder="绝对路径；目录与文件由系统自动判定，可留空"
          />
        </label>

        <label class="field">
          <span class="lab">备注</span>
          <textarea v-model="form.remark" class="inp area" rows="3" />
        </label>

        <ExtraFieldSection :type-id="form.typeId" />

        <div class="form-foot">
          <RouterLink class="btn" to="/resources">取消</RouterLink>
          <button class="btn btn-primary" type="submit" :disabled="!canSubmit" data-test="save">
            保存
          </button>
        </div>
      </form>
    </div>
  </AppShell>
</template>

<style scoped>
.form-content {
  padding: 20px 24px;
  overflow: auto;
}

.card-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 760px;
  padding: 22px 24px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
}

.codestrip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
  background: var(--surface-2);
}

.pcode {
  width: 220px;
  font-family: var(--font-mono);
  color: var(--brass);
}

.form-foot {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
  padding-top: 6px;
}
</style>
