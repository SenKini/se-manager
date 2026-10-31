# ADR 0003：Nuitka standalone 打包

## 状态

已接受（2026-10-24）；发行形态后续有调整（见 [ADR 0004](0004-desktop-shell-and-onefile.md)），本文的路径解析与 SQLite 布局仍然有效。

## 背景

目标用户在 Windows 运行，不希望安装 Python 或 Node；前端是静态产物，后端是本地 HTTP 服务。

## 决策

1. 用 Nuitka `--standalone` 打出单目录发行包，包含 Python 运行时、后端依赖、`web/` 前端产物与 `migrations/`。
2. 进程启动后监听 `127.0.0.1:8765`，浏览器访问（后由 [ADR 0004](0004-desktop-shell-and-onefile.md) 改为桌面窗口）；不注册系统服务，不写注册表。
3. 编译态路径以可执行文件所在目录为根（`core/paths.py: is_frozen()`）；用户数据已改为随 exe 同目录，见 ADR 0004。
4. 打包脚本 `packaging/nuitka/build.py` 先构建前端，再调用 Nuitka，并校验产物。

## 后果

- 发行包体积较大（包含 Python 运行时），换取零依赖安装。
- 首次构建需要 C 编译器；Nuitka 可在 Windows 上自动下载 MinGW。
