<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'

import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'
import { createResource, getResource, pickFile, updateResource } from '../api'
import ExtraFieldSection from '../components/ExtraFieldSection.vue'
import { buildTypeOptions } from '../typeOptions'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { ExtraInput, Resource, ResourceInput } from '../types'

const route = useRoute()
const router = useRouter()

const form = reactive({
  title: '',
  typeId: null as number | null,
  authorId: null as number | null,
  correctionId: null as number | null,
  alias: '',
  date: '',
  coverPath: '',
  filePath: '',
  remark: '',
})

const parent = ref<Resource | null>(null)
const extras = ref<Record<number, string>>({})
const code = ref('')
const typeRoots = ref<DictNode[]>([])
const currentTypeLabel = ref('')
const corrections = ref<DictNode[]>([])
const authors = ref<AuthorOption[]>([])
const submitting = ref(false)
const picking = ref(false)
const error = ref('')

const resourceId = computed(() => {
  const raw = route.params.id
  return typeof raw === 'string' && /^\d+$/.test(raw) ? Number(raw) : null
})
const isEdit = computed(() => resourceId.value !== null)
const canSubmit = computed(() => form.title.trim().length > 0 && !submitting.value)
const isChild = computed(() => parent.value !== null)
const heading = computed(() => {
  if (isEdit.value) return isChild.value ? '编辑二级资源' : '编辑资源'
  return isChild.value ? '新增二级资源' : '新增资源'
})
const parentId = computed(() => {
  const raw = route.query.parent_id
  return typeof raw === 'string' && /^\d+$/.test(raw) ? Number(raw) : null
})

function blankToNull(value: string): string | null {
  const text = value.trim()
  return text ? text : null
}

const typeOptions = computed(() =>
  buildTypeOptions({
    roots: typeRoots.value,
    child: isChild.value,
    parentTypeId: parent.value?.type_id ?? null,
    currentId: form.typeId,
    currentLabel: currentTypeLabel.value,
  }),
)

async function loadOptions() {
  const [tree, correctionList, authorList] = await Promise.all([
    fetchTree(),
    listOptions(RESOURCE_CORRECTION_ROOT_ID),
    listAuthorOptions(),
  ])
  typeRoots.value = tree.roots
  corrections.value = correctionList
  authors.value = authorList
}

async function loadExisting(id: number) {
  const data = await getResource(id)
  code.value = data.code
  form.title = data.title
  form.typeId = data.type_id
  currentTypeLabel.value = data.type_label ?? ''
  form.authorId = data.author_id
  form.correctionId = data.correction_id
  form.alias = data.alias ?? ''
  form.date = data.date ?? ''
  form.coverPath = data.cover_path ?? ''
  form.filePath = data.file_path ?? ''
  form.remark = data.remark ?? ''
  if (data.parent_id !== null) parent.value = await getResource(data.parent_id)
  extras.value = Object.fromEntries(
    (data.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
  )
}

async function save() {
  if (!canSubmit.value) return
  submitting.value = true
  error.value = ''
  const payload: ResourceInput = {
    title: form.title.trim(),
    type_id: form.typeId,
    author_id: form.authorId,
    correction_id: form.correctionId,
    alias: blankToNull(form.alias),
    date: blankToNull(form.date),
    cover_path: blankToNull(form.coverPath),
    file_path: blankToNull(form.filePath),
    remark: blankToNull(form.remark),
    extras: buildExtras(),
    parent_id: isEdit.value ? undefined : (parent.value?.id ?? null),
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

function onTypeChange() {
  extras.value = {}
}

function buildExtras(): ExtraInput[] {
  return Object.entries(extras.value).map(([fieldId, value]) => ({
    field_id: Number(fieldId),
    value: blankToNull(value),
  }))
}

async function pickCover() {
  if (picking.value) return
  picking.value = true
  error.value = ''
  try {
    const selected = await pickFile({
      title: '选择封面图片',
      filterLabel: '图片',
      filterPattern: '*.png;*.jpg;*.jpeg;*.webp;*.bmp',
    })
    if (selected) form.coverPath = selected
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    picking.value = false
  }
}

const goBack = () => router.push({ name: 'resources' })

async function loadParentContext() {
  const id = parentId.value
  if (isEdit.value || id === null) return
  const data = await getResource(id)
  parent.value = data
  form.typeId = data.type_id
  currentTypeLabel.value = data.type_label ?? ''
}

onMounted(async () => {
  try {
    await loadOptions()
    if (resourceId.value !== null) await loadExisting(resourceId.value)
    else await loadParentContext()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>{{ heading }}</h1>
        <p class="sub">{{ isEdit ? '修改后会写一条编辑日志' : '编号在保存时按类型自动生成' }}</p>
      </div>
      <div class="acts">
        <el-button @click="goBack">返回列表</el-button>
      </div>
    </header>

    <section class="form-content">
      <el-form class="card-form" label-position="top" @submit.prevent="save">
        <div class="codestrip">
          <span class="lab">编号</span>
          <el-input
            data-test="code"
            class="pcode"
            :model-value="code || '保存后自动生成'"
            readonly
          />
        </div>

        <el-alert
          v-if="error"
          class="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
        />

        <el-form-item v-if="isChild" label="上级资源">
          <el-input
            data-test="parent"
            :model-value="parent ? parent.code + ' ' + parent.title : ''"
            readonly
          />
        </el-form-item>

        <div class="form-grid">
          <el-form-item label="标题" required>
            <el-input data-test="title" v-model="form.title" placeholder="资源标题" clearable />
          </el-form-item>
          <el-form-item>
            <template #label>
              类型
              <span v-if="isChild" class="lab-hint">二级默认继承上级类型</span>
            </template>
            <el-select
              data-test="type"
              v-model="form.typeId"
              placeholder="选择类型"
              clearable
              filterable
              @change="onTypeChange"
            >
              <el-option
                v-for="type in typeOptions"
                :key="type.id"
                :label="type.label"
                :value="type.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="别名">
            <el-input v-model="form.alias" placeholder="别名 / 原名" clearable />
          </el-form-item>
          <el-form-item label="作者">
            <el-select v-model="form.authorId" placeholder="选择作者" clearable filterable>
              <el-option
                v-for="author in authors"
                :key="author.id"
                :label="author.name"
                :value="author.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="日期">
            <el-date-picker
              v-model="form.date"
              type="date"
              value-format="YYYY-MM-DD"
              placeholder="选择日期"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="封面路径">
            <el-input
              v-model="form.coverPath"
              data-test="cover"
              placeholder="点「选择文件」或直接填写路径"
              clearable
            >
              <template #append>
                <el-button data-test="pick-cover" :loading="picking" @click="pickCover">
                  选择文件
                </el-button>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item label="修正情况">
            <el-select v-model="form.correctionId" placeholder="选择修正情况" clearable>
              <el-option
                v-for="item in corrections"
                :key="item.id"
                :label="item.label"
                :value="item.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="文件路径">
            <el-input v-model="form.filePath" placeholder="相对路径，可留空" clearable />
          </el-form-item>
        </div>

        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="补充说明" />
        </el-form-item>

        <ExtraFieldSection v-model="extras" :type-id="form.typeId" />

        <footer class="form-foot">
          <el-button @click="goBack">取消</el-button>
          <el-button
            data-test="save"
            type="primary"
            native-type="submit"
            :disabled="!canSubmit"
            :loading="submitting"
          >
            保存
          </el-button>
        </footer>
      </el-form>
    </section>
  </AppShell>
</template>
