import { spawn } from 'node:child_process'

import { resolvePython, repoRoot } from './python.mjs'

const isWindows = process.platform === 'win32'
const pnpm = isWindows ? 'pnpm.cmd' : 'pnpm'

const api = spawn(
  resolvePython(),
  [
    '-m',
    'uvicorn',
    'se_manager.app:create_app',
    '--factory',
    '--host',
    '127.0.0.1',
    '--port',
    '8765',
    '--reload',
  ],
  { cwd: repoRoot, stdio: 'inherit', shell: isWindows },
)

const web = spawn(pnpm, ['--dir', 'apps/web', 'dev'], {
  cwd: repoRoot,
  stdio: 'inherit',
  shell: isWindows,
})

function shutdown(code = 0) {
  api.kill()
  web.kill()
  process.exit(code)
}

for (const child of [api, web]) {
  child.on('exit', (code) => {
    if (code) {
      shutdown(code)
    }
  })
}

process.on('SIGINT', () => shutdown(0))
process.on('SIGTERM', () => shutdown(0))
