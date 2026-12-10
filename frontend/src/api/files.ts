import { api } from '@/api/client'

export interface PickFileOptions {
  title?: string
  filterLabel?: string
  filterPattern?: string
  initialDir?: string
}

/** 调用后端原生文件对话框；用户取消时返回 null。 */
export async function pickFile(options: PickFileOptions = {}): Promise<string | null> {
  const result = await api.post<{ path: string | null }>('/files/pick', {
    title: options.title,
    filter_label: options.filterLabel,
    filter_pattern: options.filterPattern,
    initial_dir: options.initialDir,
  })
  return result.path
}

/** 调用后端原生的「浏览文件夹」对话框；用户取消时返回 null。 */
export async function pickDirectory(title = '选择目录'): Promise<string | null> {
  const result = await api.post<{ path: string | null }>('/files/pick-dir', { title })
  return result.path
}
