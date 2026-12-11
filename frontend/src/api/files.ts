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

/** 读取本地文件为 base64（去掉 data URL 前缀），用于上传 xlsx。 */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = reader.result
      if (typeof result !== 'string') {
        reject(new Error('读取文件失败'))
        return
      }
      const comma = result.indexOf(',')
      resolve(comma >= 0 ? result.slice(comma + 1) : result)
    }
    reader.onerror = () => reject(reader.error ?? new Error('读取文件失败'))
    reader.readAsDataURL(file)
  })
}
