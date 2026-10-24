# Nuitka 打包

把后端与前端产物打成一个免安装目录，双击 `se-manager.exe` 后访问 <http://127.0.0.1:8765>。

## 前置条件

- 已安装后端依赖：`pnpm run setup:backend`
- 已安装 Nuitka（打包专用 extra，只发 sdist，安装较慢）：`.venv/Scripts/python -m pip install -e "apps/api[packaging]"`
- 已安装前端依赖：`pnpm install`
- Windows 首次构建会下载 C 编译器（`--assume-yes-for-downloads`）

## 构建

```bash
pnpm run package
```

等价于 `python packaging/nuitka/build.py`。只想复用已有 `apps/web/dist` 时加 `--skip-web`。

本机实测：首次全量约 15 分钟，缓存命中后重建约 3–5 分钟（编译 Python 层与 C 代码）；Nuitka 的缓存默认放在
`build/nuitka-cache/`（脚本设置 `NUITKA_CACHE_DIR`），清理 `build/` 即可重置。

## 产物布局

```text
build/nuitka/se-manager.dist/
├── se-manager.exe
├── web/            # 由 apps/web/dist 复制
├── migrations/     # SQLite 迁移脚本
└── ...             # Python 运行时与依赖
```

数据库不写入安装目录：默认位于系统用户数据目录（`platformdirs` 解析），可用 `SE_MANAGER_DATA_DIR` 覆盖。