# ADR 0004：桌面窗口（pywebview + WebView2）与单文件发行

## 状态

已接受（2026-10-25）；发行形态已于 2026-10-31 改为 standalone 便携版，见
[ADR 0006](0006-portable-standalone.md)，本文中的 onefile 相关决策不再生效。

## 背景

目标形态是“点开 exe 就是一个桌面应用”，不接受再打开浏览器访问 `127.0.0.1`。备选方案：

- Electron / Tauri 外壳：引入第二套 UI 运行时与技术栈，与 Nuitka 打包路线重复；
- 继续浏览器 + 桌面快捷方式：不满足“桌面应用”体验；
- 内嵌 WebView：Windows 10/11 已普遍自带 WebView2（Edge 运行时），复用现成前端零改造成本。

## 决策

1. 用 pywebview（WinForms 后端 + pythonnet）承载窗口，渲染本机 FastAPI 服务；窗口 1280×820，最小 960×600。
2. 不随包分发 WebView2 安装器：Win10/11 自带运行时；缺失时窗口启动失败并弹窗提示。
3. 发行改为 Nuitka `--onefile`：单个 `se-manager.exe`，内含 Python 运行时、`web/` 前端产物、
   `migrations/` 与 .NET 桥接 DLL，并关闭控制台窗口（`--windows-console-mode=disable`）。
4. 入口 `se_manager.desktop`：自动挑空闲端口 → 后台线程起 uvicorn → 轮询 `/api/health` → 打开窗口；
   关窗后停服务。`--serve` 只起服务（默认 :8765）便于排查。
5. 冻结态数据目录就是 exe 所在目录（便携形态）：数据库 `<exe 目录>/se-manager.db`、日志
   `<exe 目录>/logs/se-manager.log`；开发态写仓库内 `build/data`（2026-10-25 起，不再依赖系统用户目录）。启动失败用 `MessageBoxW` 兜底
   （exe 目录靠 onefile 父进程路径解析：子进程的 `sys.executable` 指向 `%TEMP%` 解包缓存，
   直接用会把数据库写进缓存目录，移动 exe 后就「读不到同目录的 db」）
   （没有控制台）。
6. 编译态路径根改为 `Path(__file__).resolve().parents[2]`：onefile 会把包解到临时目录，
   而 `sys.argv[0]` 指向 exe 所在目录，取不到 `web/` 与 `migrations/`。

## 后果

- 发行包约 70–90 MB（onefile 内含 Python 与依赖），首次启动需解包到 `%TEMP%\se-manager\<版本号>`（数秒）。
  2026-10-25 起改用 `--onefile-cache-mode=cached` + 固定 `--onefile-tempdir-spec`：解包目录保留，
  之后每次启动只做 CRC 校验（实测 1.3 s → 0.2 s 就绪），代价是约 100 MB 缓存占用、可随时删除。
- 仅支持 Windows；CI 与测试环境不安装 pywebview，靠 `se_manager.desktop` 的懒加载隔离 GUI 依赖。
- 开发态仍用 `pnpm dev` + 浏览器（热更新更快）；桌面形态预览需先 `pnpm build:web`，
  再 `.venv/Scripts/python -m se_manager.desktop`。
- 发行 exe 所在目录与 `%TEMP%`（onefile 解包目录）必须是纯 ASCII 路径：.NET Framework 对含非 ASCII
  字符的路径 `Assembly.LoadFrom` 会判为“网络位置”并拒绝加载（`0x80131515`），表现为窗口启动失败。
  `desktop.explain_error()` 已把这条提示附到错误弹窗与日志里；`--serve` 模式不受影响。
- 数据与 exe 同目录意味着 exe 不能放在只读位置（`Program Files`、只读盘）；换机器/换目录等于换数据库，
  备份就是把 exe 目录连同 `se-manager.db` 一起拷走。
- 实测（2026-10-25）：窗口在 ASCII 依赖路径下打开成功（EnumWindows 见标题 `se-manager`、1280×820）；
  onefile 产物在含中文路径下的解包、HTTP、SQLite 迁移与 SPA 回退同样验证通过。
