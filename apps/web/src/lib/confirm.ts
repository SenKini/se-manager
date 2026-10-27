import { ElMessageBox } from 'element-plus'

/**
 * 破坏性操作前的二次确认：确认返回 true，取消/关闭返回 false（R-026 / R-027）。
 * 各处共用同一套按钮与样式，避免每个列表页各写一遍 try/catch。
 */
export async function confirmAction(
  text: string,
  title: string,
  confirmText = '确定',
): Promise<boolean> {
  try {
    await ElMessageBox.confirm(text, title, {
      type: 'warning',
      confirmButtonText: confirmText,
      cancelButtonText: '取消',
    })
    return true
  } catch {
    return false
  }
}
