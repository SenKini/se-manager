# ADR 0006：改回 standalone 便携版

## 状态

已接受（2026-10-31）；取代 [ADR 0004](0004-desktop-shell-and-onefile.md) 的 onefile 发行部分。

## 背景

单文件 onefile 依赖启动时自解压到 `%TEMP%\se-manager\<版本号>`。一次真实故障中，
外层 exe 在解包缓存阶段写 `<缓存>\se-manager-2.3.0.exe` 失败，进程直接退出，窗口和弹窗都没有，
用户看到的是“双击无反应”。onefile 还带来首次启动开销、额外约 100 MB 缓存和杀毒软件误报面。

便携版的诉求是：目录可整体拷贝、双击即用、数据随程序走、不依赖安装器，也不引入自解压缓存。

## 决策

1. 打包改为 Nuitka `--mode=standalone`，产物为 `build/nuitka/se-manager-<版本号>/` 目录，
   内含 exe、Python 运行时、`web/`、`migrations/` 与 .NET/WebView2 桥接 DLL；同时打一个同名 zip。
2. 不再使用 `--onefile`、`--onefile-cache-mode`、`--onefile-tempdir-spec`。
3. `core/paths.py` 删除 `NUITKA_ONEFILE_PARENT` / `onefile_parent_dir()`：
   standalone 下 `sys.executable` 就在便携目录里，数据目录直接取 exe 所在目录。
4. 运行入口、窗口尺寸、`--serve`、数据目录与日志策略保持不变。

## 后果

- 双击 exe 直接启动，不再自解压、不再有 onefile 缓存目录；启动更快，也没有缓存写失败导致的静默退出。
- 发行物从单个 exe 变成一个目录（可整体压成 zip）。移动程序时必须连同 `se-manager.db` 与 `backup/` 一起移动。
- 目录体积比压缩后的单文件大，但比 onefile 解压后的常驻缓存可控。
- 中文路径：便携版不再经过 onefile 解包；pywebview/.NET 依赖可从中文目录加载（已验证），
  因此不再把“纯 ASCII 路径”作为硬限制，但仍要求程序目录可写、避免只读盘或网络盘。
