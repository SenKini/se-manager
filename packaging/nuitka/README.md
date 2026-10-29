# Nuitka 打包（单文件 exe）

把后端、前端产物与迁移脚本打成一个 `se-manager-2.2.0.exe`（文件名含版本号）；双击打开原生窗口
（pywebview + 系统 WebView2），不需要浏览器，也不需要用户安装 Python/Node。

## 前置条件

- 后端依赖：`pnpm run setup:backend`
- 打包依赖（Nuitka + pywebview；Nuitka 只发 sdist，安装较慢）：
  `.venv/Scripts/python -m pip install -e "apps/api[packaging]"`
- 前端依赖：`pnpm install`
- Windows 10/11 自带 WebView2 运行时（Win7/8 需另装 Evergreen Runtime）
- MSVC（Visual Studio Build Tools 的“使用 C++ 的桌面开发”）；首次构建 Nuitka 会按需下载工具

## 构建

```bash
pnpm run package                                # 先 build:web，再 onefile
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
├── se-manager-2.2.0.exe  # 单文件发行包（Python 运行时 + web/ + migrations/ + WebView2 桥接 DLL，文件名含版本号）
└── launcher.build/     # 编译中间目录，可删
```

构建前会自动删除旧版 `se-manager.dist/` 与上次中断留下的中间目录。若上一次运行的程序还没退出，
exe 会被占用，脚本会提示先关闭窗口（或 `taskkill /IM se-manager-2.2.0.exe /T /F`）。

脚本会把子进程的 `TMP`/`TEMP` 指到仓库内 `build/tmp/nuitka`：链接器默认往系统 `%TEMP%` 写
`lnk{...}.tmp`，在受限环境里会失败成 `LNK1104` / `scons: *** [_nuitka_temp.dll] Error 1104`。

## 运行行为

- 双击 exe：首次启动解包到 `%TEMP%\se-manager\<版本号>`（数秒），之后复用该目录
  （`--onefile-cache-mode=cached`，命中时只做 CRC 校验，不再解压写盘）→ 挑空闲端口起本地服务
  → 打开 1280×820 窗口；删掉该目录或升级版本号会让下次启动重新解包；
- 数据：与 exe 同目录的 `se-manager.db`（便携形态，`SE_MANAGER_DATA_DIR` 可覆盖），exe 不可放在只读目录；
  目录按「真正被双击的 exe」解析——onefile 子进程里的 `sys.executable` 指向解包缓存，
  直接用会把 db 写进 `%TEMP%`，所以 `core/paths.py` 从 `NUITKA_ONEFILE_PARENT` 取父进程路径；
  移动 exe 时把 `se-manager.db` 一起挪走即可；
- 日志：exe 同目录 `logs\se-manager.log`；启动失败会弹窗提示；
- 排查：`se-manager-2.2.0.exe --serve` 只起服务（默认 8765，`SE_MANAGER_PORT` 可改），用浏览器访问。

## 已知限制

- 仅 Windows（pywebview 的 WinForms 后端 + WebView2）；
- onefile 首次启动有解包开销（之后走缓存），杀毒软件可能对自解压行为敏感；
- 解包缓存目录占用约 100 MB，位置在 `%TEMP%\se-manager\<版本号>`，可随时删除；
- **路径必须纯 ASCII**：.NET Framework 从含中文/日文等字符的路径加载程序集会失败
  （报 `System.NotSupportedException: 尝试从一个网络位置加载程序集` 或 `0x80131515`），
  所以 exe 所在目录与 `%TEMP%`（onefile 解包目录）都不应含非 ASCII 字符，否则窗口起不来
  （日志与弹窗里会有提示）。只起服务的 `--serve` 模式不受影响；
- 打包依赖里的 pywebview 只对 win32 生效，Linux/macOS 只跑门禁、不出包。
