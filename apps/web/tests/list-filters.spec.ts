import { nextTick, ref } from 'vue'
import { beforeEach, describe, expect, it } from 'vitest'

import { clearFilters, keepFilters } from '@/lib/listFilters'

describe('listFilters', () => {
  beforeEach(() => clearFilters())

  it('再次进入同一页面时回填筛选值', async () => {
    const keyword = ref('')
    const typeId = ref<number | null>(null)
    keepFilters('resource', { keyword, typeId })
    keyword.value = '动画'
    typeId.value = 203
    await nextTick()

    const restoredKeyword = ref('')
    const restoredTypeId = ref<number | null>(null)
    keepFilters('resource', { keyword: restoredKeyword, typeId: restoredTypeId })

    expect(restoredKeyword.value).toBe('动画')
    expect(restoredTypeId.value).toBe(203)
  })

  it('切换菜单后清空筛选值', () => {
    const keyword = ref('')
    keepFilters('author', { keyword })
    keyword.value = '某某'

    clearFilters()

    const fresh = ref('')
    keepFilters('author', { keyword: fresh })
    expect(fresh.value).toBe('')
  })

  it('不同页面的筛选互不影响', async () => {
    const keyword = ref('')
    const level = ref('')
    keepFilters('resource', { keyword })
    keepFilters('log', { level })
    keyword.value = '漫画'
    level.value = 'WARN'
    await nextTick()

    const logLevel = ref('')
    keepFilters('log', { level: logLevel })
    expect(logLevel.value).toBe('WARN')
  })

  it('页码一起被记住：第 2 页编辑完回来还是第 2 页', async () => {
    const page = ref(1)
    keepFilters('resource', { page })
    page.value = 2
    await nextTick()

    const restored = ref(1)
    keepFilters('resource', { page: restored })
    expect(restored.value).toBe(2)
  })
})

describe('listFilters 筛选项', () => {
  it('修正情况筛选同样会被记住', async () => {
    const correctionId = ref<number | null>(null)
    keepFilters('resource', { correctionId })
    correctionId.value = 501
    await nextTick()

    const restored = ref<number | null>(null)
    keepFilters('resource', { correctionId: restored })
    expect(restored.value).toBe(501)
  })
})
