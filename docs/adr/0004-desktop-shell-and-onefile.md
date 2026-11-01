# ADR 0004：桌面窗口（pywebview + WebView2）与单文件发行

## 状态

已接受（2026-10-25）。本文的窗口外壳、`--serve`、单文件发行与数据目录决策仍然有效。

## 背景

目标形态是“点开 exe 就是一个桌面应用”，不接受再打开浏览器访问 `127.0.0.1`。
Electron/Tauri 会引入第二套 UI 运行时，浏览器 + 桌面快捷方式不满足体验；Windows 10/11 普遍自带 WebView2，内嵌 WebView 可复用现有前端。

## 决策

1. 用 pywebview（WinForms 后端 + pythonnet）承载窗口，渲染本机 FastAPI 服务；窗口 1280×820，最小 960×600。
2. 不随包分发 WebView2 安装器：Win10/11 自带运行时；缺失时窗口启动失败并弹窗提示。
3. 入口 `se_manager.desktop`：自动挑空闲端口 → 后台线程起 uvicorn → 轮询 `/api/health` → 打开窗口，关窗后停服务；`--serve` 只起服务（默认 :8765）便于排查。
4. 发行物为单个 exe，数据目录随外层 exe：数据库 `<exe 目录>/se-manager.db`；开发态写仓库内 `build/data`。
   onefile 解包缓存、`__compiled__.containing_dir` 路径解析与 `<exe>.config` 中文路径方案见 `packaging/nuitka/README.md`。

## 后果

- 发行包约 70–90 MB；首次启动解包到 `%TEMP%\se-manager\<版本号>`，缓存约 100 MB。
- 仅支持 Windows；CI 与测试不安装 pywebview，靠 `se_manager.desktop` 的懒加载隔离 GUI 依赖。
- 开发态仍用 `pnpm dev` + 浏览器；桌面形态预览需先 `pnpm build:web`，再 `.venv/Scripts/python -m se_manager.desktop`。
- 数据与 exe 同目录意味着 exe 不能放在只读位置；换目录等于换数据库，备份就是把 exe 目录连同 `se-manager.db` 一起拷走。
- 构建产物会继承构建目录与打包进程的完整性标签：在 Low 标签目录（DSH 沙箱工作区）里构建、或
  `.venv/Scripts/python.exe` 自身为 Low 时，exe 需要 `icacls <exe> /setintegritylevel Medium`，否则解包写 `%TEMP%` 失败、
  双击无反应；`build.py` 已内置进程预检与产物修复，失败会中断构建。
