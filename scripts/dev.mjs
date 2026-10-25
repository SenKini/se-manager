import { spawn } from 'node:child_process'
import { createServer } from 'node:net'

import { resolvePython, repoRoot } from './python.mjs'

const API_PORT = 8765
const isWindows = process.platform === 'win32'
const pnpm = isWindows ? 'pnpm.cmd' : 'pnpm'

function probePort(port) {
  return new Promise((resolve) => {
    const server = createServer()
    server.once('error', () => resolve(false))
    server.once('listening', () => server.close(() => resolve(true)))
    server.listen(port, '127.0.0.1')
  })
}

if (!(await probePort(API_PORT))) {
  console.error(
    [
      '端口 ' + API_PORT + ' 已被占用，后端没有启动。',
      '多半是上一次 pnpm dev 的 uvicorn 还在跑。uvicorn --reload 不会挂载新增路由，',
      '复用旧进程会看到 Method Not Allowed、模板下载成 .htm 之类的假故障。',
      isWindows
        ? '查占用：Get-NetTCPConnection -LocalPort ' + API_PORT + ' -State Listen'
        : '查占用：ss -ltnp | grep ' + API_PORT,
      isWindows
        ? '杀掉：cmd /c "taskkill /PID <pid> /T /F"（必须杀进程树，否则子进程仍占端口）'
        : '杀掉：kill -9 <pid>',
    ].join('\n'),
  )
  process.exit(1)
}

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
    String(API_PORT),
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
