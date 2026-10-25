import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as backupApi from '@/features/backup/api'
import BackupDialog from '@/features/backup/components/BackupDialog.vue'

vi.mock('@/features/backup/api', () => ({
  listBackups: vi.fn(),
  createBackup: vi.fn(),
}))

const api = vi.mocked(backupApi)

beforeEach(() => {
  vi.clearAllMocks()
  api.listBackups.mockResolvedValue({
    items: [],
    total: 0,
    dir: 'D:/backup',
  })
  api.createBackup.mockResolvedValue({
    name: 'se-manager_20261025_120000.db',
    path: 'D:/backup/se-manager_20261025_120000.db',
    size_bytes: 1024,
    size_label: '1.0 KB',
    created_at: '2026-10-25 12:00:00',
  })
})

describe('BackupDialog', () => {
  it('打开时读取备份目录，点击立即备份调用创建接口', async () => {
    const wrapper = mount(BackupDialog, {
      props: { visible: false },
      global: { plugins: [ElementPlus] },
      attachTo: document.body,
    })
    await wrapper.setProps({ visible: true })
    await flushPromises()
    expect(api.listBackups).toHaveBeenCalled()
    expect(document.body.textContent).toContain('D:/backup')

    const button = document.querySelector('[data-test="create-backup"]')
    expect(button).toBeTruthy()
    ;(button as HTMLElement).click()
    await flushPromises()
    expect(api.createBackup).toHaveBeenCalled()
    wrapper.unmount()
  })
})
