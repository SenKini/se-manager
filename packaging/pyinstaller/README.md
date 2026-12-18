# PyInstaller 打包（单文件 exe）

把后端、前端产物、迁移脚本与 .NET 加载配置打成一个**单文件 exe**：
`build/pyinstaller/se-manager-<版本号>.exe`。双击打开原生窗口（pywebview + 系统 WebView2），
不需要浏览器，也不需要用户安装 Python/Node。数据库写在 exe 同目录，中文路径可直接运行。

## 前置条件

- 后端依赖：`python scripts/setup_backend.py`（建 `backend/.venv`）
- 打包依赖（PyInstaller + pywebview）：
  `backend/.venv/Scripts/python -m pip install -e "backend[packaging]"`
- 前端依赖：`cd frontend && pnpm install`
- Windows 10/11 自带 WebView2 运行时（Win7/8 需另装 Evergreen Runtime）
- 不需要 MSVC：PyInstaller 的 bootloader 是预编译好的 wheel，构建只做打包不属于编译

## 构建

```bash
python packaging/pyinstaller/build.py             # 先构建 frontend/dist，再生成单文件 exe
python packaging/pyinstaller/build.py --skip-web  # 复用已有 frontend/dist
```

打包入口只有这一个 Python 脚本：它直接调 `node` 跑 Vite 编译前端，不经过 pnpm/npm；
类型检查与测试已不在打包路径上，需要时自己先跑前端测试。

实测：全量构建 2–5 分钟。解析缓存与 bootloader 缓存在 `build/pyinstaller-cache/`
（脚本设置 `PYINSTALLER_CONFIG_DIR`），
中间产物在 `build/pyinstaller/work/`，删除 `build/` 即重置。

## 图标与版本信息

- exe 与任务栏图标取自 `packaging/icons/se-manager.ico`（纸卡 + 「库」+ 黄铜细框），
  由 `packaging/icons/make_icons.py` 生成（需 Pillow，不在仓库依赖里；Web 端 favicon 也在同一脚本里产出）。
  浏览器侧用 `frontend/public/icon.svg` 矢量母版，改图标时两处保持同一套配色与比例。
- 构建脚本会生成 `build/pyinstaller/version_info.txt`（VSVersionInfo），让资源管理器里能看到
  文件版本与产品名；版本号来自 `se_manager/core/version.py`。

## 产物

```text
build/pyinstaller/
├── se-manager-<版本号>.exe   # 单文件：整个拷走即可，数据库写在它旁边
├── se-manager-<版本号>.spec  # 本次构建的 spec（可删，下次重建）
├── version_info.txt          # 版本资源（可删）
└── work/                     # 中间目录，可删
```

构建前会清掉 `se-manager-*` 旧产物、旧 spec 与 `version_info.txt`；`work/` 保留给 PyInstaller 复用。
若上次运行的程序还没退出，exe 会被占用，脚本会提示先关闭窗口
（或 `taskkill /IM se-manager-<版本号>.exe /T /F`）。

## 运行行为

- 双击 exe：PyInstaller 先把 payload 解包到 `%TEMP%\_MEI<随机>`，再挑空闲端口起本地服务 →
  打开 1280×820 窗口，关窗即停服务；解包目录在进程退出后清理；
- 数据：与 exe 同目录的 `se-manager.db`（`SE_MANAGER_DATA_DIR` 可覆盖），exe 不可放在只读目录；
  移动程序时把 exe 与 `se-manager.db` 一起挪走即可；
- 日志：只写数据库（`log` 表）；启动失败会弹窗提示，日志里会打印解包目录与 .NET 配置路径；
- 排查：`se-manager-<版本号>.exe --serve` 只起服务（默认 8765，`SE_MANAGER_PORT` 可改），用浏览器访问；
  exe 以窗口子系统编译，双击不会弹 cmd 黑框。从 cmd/PowerShell 启动 `--serve` 时
  `desktop.attach_parent_console()` 会挂到父控制台继续输出；双击场景没有父控制台，
  stdout/stderr 指向空设备，启动失败由 `desktop.report_error()` 弹窗提示。

## 中文路径

`.NET Framework` 的 `Assembly.LoadFrom` 默认把含非 ASCII 字符的路径判定为“远程位置”并抛
`FileLoadException`（HRESULT `0x80131515`），pythonnet 的 `Python.Runtime.dll` 与 WebView2 的
桥接程序集都会加载失败，表现为“中文路径下双击无反应/窗口打不开”。

PyInstaller onefile 的进程镜像是外层 exe，CLR 只会去找 `<外层 exe>.config`，读不到
payload 里的那份，因此**显式指定**：

1. `build.py` 把 `windows-app.config` 以 `--add-data` 打进 payload（解压到 `_MEIPASS` 根目录）；
2. `core.paths.dotnet_config_path()` 在 `_MEIPASS` 下定位它；
3. `desktop.configure_dotnet()` 在 `import webview`（进而 `import clr`）**之前**调用
   `pythonnet.set_runtime("netfx", config_file=...)`，把它作为 AppDomain 的配置文件。

配置内容只有一项 `loadFromRemoteSources enabled="true"`，模板见 `windows-app.config`。
顺序不能反：.NET 运行时在 `clr` 首次导入时才初始化，之后再改 AppDomain 配置无效。
应用失败时只记 WARNING 并退回 CLR 默认配置，不会因此打不开窗口。

## 完整性级别（“双击无反应”的另一类原因）

如果构建目录本身带 Windows **低完整性标签**（Low，例如 DSH 沙箱工作区），产出的 exe 会继承这个标签。
带 Low 标签的 exe 双击后以低完整性进程运行，**无法写入 `%TEMP%` 和普通用户目录**，onefile 解包直接失败：

`Error, failed to open '<解包目录>\...' for writing.`

双击时没有任何窗口和提示；从终端运行时 desktop 会挂到父控制台，能看到这行错误。

`build.py` 会先检查打包进程自身的完整性级别，再在构建完成后自动执行：

```powershell
icacls "build\pyinstaller\se-manager-<版本号>.exe" /setintegritylevel Medium
```

任何一步失败都会**直接中断构建**，不会悄悄产出打不开的 exe。如果报“打包进程运行在 Low”，说明
`backend\.venv\Scripts\python.exe` 本身继承了 Low 标签（虚拟环境建在 Low 目录里），在普通 PowerShell 执行一次：

```powershell
icacls "backend\.venv\Scripts\python.exe" /setintegritylevel Medium
icacls "build\pyinstaller" /setintegritylevel Medium
```

然后重新 `python packaging/pyinstaller/build.py`。**已经拷到别处的 exe 也要对目标文件执行一次**再双击；
注意“移动”会保留原标签，而“复制”到普通目录会重新继承（通常是 Medium）。

## 已知限制

- 仅 Windows（pywebview 的 WinForms 后端 + WebView2）；
- 单文件内含 Python 运行时与依赖，每次启动都要解包（约 1–3 秒）；
- 打包依赖里的 pywebview 只对 win32 生效，Linux/macOS 只跑测试、不出包。
