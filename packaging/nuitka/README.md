# Nuitka 打包（单文件 exe）

把后端、前端产物、迁移脚本与 .NET 加载配置打成一个**单文件 exe**：
`build/nuitka/se-manager-<版本号>.exe`。双击打开原生窗口（pywebview + 系统 WebView2），
不需要浏览器，也不需要用户安装 Python/Node。数据库写在 exe 同目录，中文路径可直接运行。

## 前置条件

- 后端依赖：`pnpm run setup:backend`
- 打包依赖（Nuitka + pywebview；Nuitka 只发 sdist，安装较慢）：
  `.venv/Scripts/python -m pip install -e "apps/api[packaging]"`
- 前端依赖：`pnpm install`
- Windows 10/11 自带 WebView2 运行时（Win7/8 需另装 Evergreen Runtime）
- MSVC（Visual Studio Build Tools 的“使用 C++ 的桌面开发”）；首次构建 Nuitka 会按需下载工具

## 构建

```bash
pnpm run package                                # 先 build:web，再生成单文件 exe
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
├── se-manager-<版本号>.exe  # 单文件：整个拷走即可，数据库写在它旁边
└── launcher.build/          # 编译中间目录，可删
```

构建前会清理 `se-manager-*` 旧 exe、旧便携目录 / zip 和 Nuitka 中间目录。若上一次运行的程序还没退出，
exe 会被占用，脚本会提示先关闭窗口（或 `taskkill /IM se-manager-<版本号>.exe /T /F`）。

脚本会把子进程的 `TMP`/`TEMP` 指到仓库内 `build/tmp/nuitka`：链接器默认往系统 `%TEMP%` 写
`lnk{...}.tmp`，在受限环境里会失败成 `LNK1104` / `scons: *** [_nuitka_temp.dll] Error 1104`。

## 运行行为

- 双击 exe：先把 payload 解包到 `%TEMP%\se-manager\<四段版本号>`（cached：第一次解包，之后只做 CRC 校验），
  再挑空闲端口起本地服务 → 打开 1280×820 窗口，关窗即停服务；
- 数据：与 exe 同目录的 `se-manager.db`（`SE_MANAGER_DATA_DIR` 可覆盖），exe 不可放在只读目录；
  移动程序时把 exe 与 `se-manager.db` 一起挪走即可；
- 日志：只写数据库（`log` 表）；启动失败会弹窗提示，日志里会打印解包目录与 `<exe>.config` 路径；
- 排查：`se-manager-<版本号>.exe --serve` 只起服务（默认 8765，`SE_MANAGER_PORT` 可改），用浏览器访问；
  exe 以 `--windows-console-mode=attach` 编译，在 cmd/PowerShell 里启动时能看到启动与解包错误。

## 中文路径

打包时 `windows-app.config` 会作为数据文件随 payload 解压成 `<exe>.config`（与 onefile 子进程的 exe 同名同目录），
内容开启 `loadFromRemoteSources`。.NET Framework 的 `Assembly.LoadFrom` 默认把含非 ASCII 字符的路径判定为
“远程位置”并抛 `0x80131515`，pythonnet 的 `Python.Runtime.dll` 与 WebView2 的桥接程序集都会加载失败；
有了这份配置，中文目录（以及中文用户名导致的 `%TEMP%` 中文解包目录）都能正常打开窗口。
配置模板见 `windows-app.config`。

## 完整性级别（“双击无反应”的另一类原因）

如果构建目录本身带 Windows **低完整性标签**（Low，例如 DSH 沙箱工作区），Nuitka 产出的 exe 会继承这个标签。
带 Low 标签的 exe 双击后以低完整性进程运行，**无法写入 `%TEMP%` 和普通用户目录**，onefile 解包直接失败：

`Error, failed to open '<解包目录>\se-manager-<版本号>.exe' for writing.`

双击时没有任何窗口和提示；从终端运行时（exe 以 attach 模式编译）能看到这行错误。

`build.py` 会先检查打包进程自身的完整性级别，再在构建完成后自动执行：

```powershell
icacls "build\nuitka\se-manager-<版本号>.exe" /setintegritylevel Medium
```

任何一步失败都会**直接中断构建**，不会悄悄产出打不开的 exe。如果报“打包进程运行在 Low”，说明
`.venv/Scripts/python.exe` 本身继承了 Low 标签（虚拟环境建在 Low 目录里），在普通 PowerShell 执行一次：

```powershell
icacls ".venv\Scripts\python.exe" /setintegritylevel Medium
icacls "build\nuitka" /setintegritylevel Medium
```

然后重新 `pnpm run package`。**已经拷到别处的 exe 也要对目标文件执行一次**再双击；
注意“移动”会保留原标签，而“复制”到普通目录会重新继承（通常是 Medium）。

## 已知限制

- 仅 Windows（pywebview 的 WinForms 后端 + WebView2）；
- 单文件内含 Python 运行时与依赖，首次启动要解包（数秒）；解包缓存位于 `%TEMP%\se-manager\<版本号>`，
  约占 100 MB，可随时删除；
- 打包依赖里的 pywebview 只对 win32 生效，Linux/macOS 只跑门禁、不出包。
