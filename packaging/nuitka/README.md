# Nuitka 打包（便携版）

把后端、前端产物与迁移脚本打成**一个可直接拷贝的目录**：`build/nuitka/se-manager-2.4.0/`。
双击目录里的 `se-manager-2.4.0.exe` 打开原生窗口（pywebview + 系统 WebView2），
不需要浏览器，也不需要用户安装 Python/Node。整个目录拷到别处即可迁移，数据写在 exe 同目录。

## 前置条件

- 后端依赖：`pnpm run setup:backend`
- 打包依赖（Nuitka + pywebview；Nuitka 只发 sdist，安装较慢）：
  `.venv/Scripts/python -m pip install -e "apps/api[packaging]"`
- 前端依赖：`pnpm install`
- Windows 10/11 自带 WebView2 运行时（Win7/8 需另装 Evergreen Runtime）
- MSVC（Visual Studio Build Tools 的“使用 C++ 的桌面开发”）；首次构建 Nuitka 会按需下载工具

## 构建

```bash
pnpm run package                                # 先 build:web，再生成 standalone 目录与 zip
python packaging/nuitka/build.py --skip-web     # 复用已有 apps/web/dist
```

实测：首次全量约 20 分钟（Python 层 + C 编译），缓存命中后 5–8 分钟。缓存目录
`build/nuitka-cache/`（脚本设置 `NUITKA_CACHE_DIR`），删除 `build/` 即重置。

## 图标

exe 与任务栏图标取自 `packaging/icons/se-manager.ico`（纸卡 + 「库」+ 黄铜细框），
由 `packaging/icons/make_icons.py` 生成（需 Pillow，不入门禁；Web 端 favicon 也在同一脚本里产出）。
浏览器侧用 `apps/web/public/icon.svg` 矢量母版，改图标时两处保持同一套配色与比例。

## 产物

```text
build/nuitka/
├── se-manager-2.4.0/              # 便携目录：整个拷走即可
│   ├── se-manager-2.4.0.exe
│   ├── web/                        # 前端静态产物
│   ├── migrations/                 # 迁移 SQL
│   └── ...                         # Python 运行时、uvicorn、WebView2 桥接 DLL
├── se-manager-2.4.0-portable.zip  # 同目录的压缩包，便于分发
└── launcher.build/                 # 编译中间目录，可删
```

构建前会清理旧 onefile 产物、旧便携目录和上次中断留下的中间目录。若上一次运行的程序还没退出，
exe 会被占用，脚本会提示先关闭窗口（或 `taskkill /IM se-manager-2.4.0.exe /T /F`）。

脚本会把子进程的 `TMP`/`TEMP` 指到仓库内 `build/tmp/nuitka`：链接器默认往系统 `%TEMP%` 写
`lnk{...}.tmp`，在受限环境里会失败成 `LNK1104` / `scons: *** [_nuitka_temp.dll] Error 1104`。

## 运行行为

- 双击 exe：直接启动，不再自解压到 `%TEMP%`，没有 onefile 缓存；挑空闲端口起本地服务
  → 打开 1280×820 窗口，关窗即停服务；
- 数据：与 exe 同目录的 `se-manager.db`（便携形态，`SE_MANAGER_DATA_DIR` 可覆盖），exe 不可放在只读目录；
  移动程序时把整个目录一起挪走即可；
- 日志：只写数据库（`log` 表）；启动失败会弹窗提示；
- 排查：`se-manager-2.4.0.exe --serve` 只起服务（默认 8765，`SE_MANAGER_PORT` 可改），用浏览器访问。

## 已知限制

- 仅 Windows（pywebview 的 WinForms 后端 + WebView2）；
- 便携目录包含 Python 运行时与依赖，体积比单文件大，但启动更快、无自解压/缓存问题；
- 路径不再要求纯 ASCII：便携版不经过 onefile 解包缓存；仍建议放在可写的本地目录，
  不要放只读盘或网络盘；
- 打包依赖里的 pywebview 只对 win32 生效，Linux/macOS 只跑门禁、不出包。
