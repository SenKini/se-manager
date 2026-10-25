<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { pickDirectory } from '@/api/files'
import AppShell from '@/components/AppShell.vue'

import { listOptions } from '@/features/dictionary/api'
import { DOWNLOAD_STATUS_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { createDownload, getDownload, updateDownload } from '../api'
import { STATUS_ARCHIVED, STATUS_DOWNLOADED, STATUS_PENDING } from '../types'
import type { DownloadInput } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const route = useRoute()
const router = useRouter()

const form = reactive({
  url: '',
  author: '',
  typeId: null as number | null,
  date: '',
  statusId: STATUS_PENDING,
  path: '',
  unzipCode: '',
  extractionCode: '',
  remark: '',
})

const types = ref<DictNode[]>([])
const statuses = ref<DictNode[]>([])
const submitting = ref(false)
const picking = ref(false)
const error = ref('')

const recordId = computed(() => {
  const raw = route.params.id
  return typeof raw === 'string' && /^\d+$/.test(raw) ? Number(raw) : null
})
const isEdit = computed(() => recordId.value !== null)
const canSubmit = computed(() => form.url.trim().length > 0 && !submitting.value)

function blankToNull(value: string): string | null {
  const text = value.trim()
  return text ? text : null
}

async function loadOptions() {
  const [typeList, statusList] = await Promise.all([
    listOptions(RESOURCE_TYPE_ROOT_ID),
    listOptions(DOWNLOAD_STATUS_ROOT_ID),
  ])
  types.value = typeList
  statuses.value = statusList
}

async function loadExisting(id: number) {
  const data = await getDownload(id)
  form.url = data.url
  form.author = data.author ?? ''
  form.typeId = data.type_id
  form.date = data.date ?? ''
  form.statusId = data.download_status_id
  form.path = data.path ?? ''
  form.unzipCode = data.unzip_code ?? ''
  form.extractionCode = data.extraction_code ?? ''
  form.remark = data.remark ?? ''
}

async function save() {
  if (!canSubmit.value) return
  if (form.statusId === STATUS_ARCHIVED) {
    error.value = '归档请走归档流程，不能直接把状态改为已归档'
    return
  }
  if (form.statusId === STATUS_DOWNLOADED && form.path.trim() === '') {
    error.value = '转为「待归档」时必须填写已下载路径'
    return
  }
  submitting.value = true
  error.value = ''
  const payload: DownloadInput = {
    url: form.url.trim(),
    author: blankToNull(form.author),
    type_id: form.typeId,
    date: blankToNull(form.date),
    download_status_id: form.statusId,
    path: blankToNull(form.path),
    unzip_code: blankToNull(form.unzipCode),
    extraction_code: blankToNull(form.extractionCode),
    remark: blankToNull(form.remark),
  }
  try {
    if (recordId.value === null) {
      await createDownload(payload)
    } else {
      await updateDownload(recordId.value, payload)
    }
    await router.push({ name: 'downloads' })
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    submitting.value = false
  }
}

async function pickPath() {
  if (picking.value) return
  picking.value = true
  error.value = ''
  try {
    const selected = await pickDirectory('选择已下载文件所在目录')
    if (selected) form.path = selected
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    picking.value = false
  }
}

const goBack = () => router.push({ name: 'downloads' })

onMounted(async () => {
  try {
    await loadOptions()
    if (recordId.value !== null) await loadExisting(recordId.value)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>{{ isEdit ? '编辑下载记录' : '新增下载记录' }}</h1>
        <p class="sub">状态按 待下载 → 待归档 → 已归档 单向推进</p>
      </div>
      <div class="acts">
        <el-button @click="goBack">返回列表</el-button>
      </div>
    </header>

    <section class="form-content">
      <el-form class="card-form" label-position="top" @submit.prevent="save">
        <el-alert
          v-if="error"
          class="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
        />

        <div class="form-grid">
          <el-form-item label="链接" required class="wide">
            <el-input
              data-test="url"
              v-model="form.url"
              placeholder="https://example.com/item"
              clearable
            />
          </el-form-item>
          <el-form-item label="作者">
            <el-input v-model="form.author" placeholder="自由填写" clearable />
          </el-form-item>
          <el-form-item label="类型">
            <el-select data-test="type" v-model="form.typeId" placeholder="选择类型" clearable>
              <el-option
                v-for="type in types"
                :key="type.id"
                :label="type.label"
                :value="type.id"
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
          <el-form-item label="状态">
            <el-select data-test="status" v-model="form.statusId">
              <el-option
                v-for="status in statuses"
                :key="status.id"
                :label="status.label"
                :value="status.id"
              />
            </el-select>
          </el-form-item>
        </div>

        <h2 class="group">下载与解压</h2>
        <div class="form-grid">
          <el-form-item label="已下载路径" class="wide">
            <el-input
              data-test="path"
              v-model="form.path"
              placeholder="转为「待归档」时必填，需为绝对路径且存在"
              clearable
            >
              <template #append>
                <el-button data-test="pick-path" :loading="picking" @click="pickPath">
                  选择目录
                </el-button>
              </template>
            </el-input>
          </el-form-item>
          <el-form-item label="解压码">
            <el-input v-model="form.unzipCode" placeholder="可留空" clearable />
          </el-form-item>
          <el-form-item label="提取码">
            <el-input v-model="form.extractionCode" placeholder="可留空" clearable />
          </el-form-item>
        </div>

        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="补充说明" />
        </el-form-item>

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

<style scoped>
.wide {
  grid-column: 1 / -1;
}

.group {
  margin: 8px 0 12px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-2);
  letter-spacing: 0.04em;
}
</style>
