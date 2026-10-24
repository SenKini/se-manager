import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const repoRoot = fileURLToPath(new URL('..', import.meta.url))

export function resolvePython() {
  if (process.env.SE_PYTHON) {
    return process.env.SE_PYTHON
  }

  const local =
    process.platform === 'win32'
      ? join(repoRoot, '.venv', 'Scripts', 'python.exe')
      : join(repoRoot, '.venv', 'bin', 'python')

  if (existsSync(local)) {
    return local
  }

  return process.platform === 'win32' ? 'python' : 'python3'
}

export function venvBinary(name) {
  const suffix = process.platform === 'win32' ? '.exe' : ''
  const dir = process.platform === 'win32' ? 'Scripts' : 'bin'
  return join(repoRoot, '.venv', dir, name + suffix)
}
