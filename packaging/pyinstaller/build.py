"""构建 PyInstaller onefile 单文件桌面程序。

用法：python packaging/pyinstaller/build.py [--skip-web]
产物：build/pyinstaller/se-manager-<版本号>.exe（单个 exe，内含前端产物、迁移脚本、
.NET 加载配置与 Python 运行时）
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPO_ROOT / "build" / "pyinstaller"
WORK_DIR = OUTPUT_DIR / "work"
WEB_DIST = REPO_ROOT / "frontend" / "dist"
FRONTEND = REPO_ROOT / "frontend"
VITE_BIN = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
NODE = "node.exe" if sys.platform == "win32" else "node"
MIGRATIONS = REPO_ROOT / "backend" / "migrations"
LAUNCHER = Path(__file__).with_name("launcher.py")
ICON = REPO_ROOT / "packaging" / "icons" / "se-manager.ico"
VERSION_FILE = REPO_ROOT / "backend" / "src" / "se_manager" / "core" / "version.py"
APP_CONFIG = Path(__file__).with_name("windows-app.config")
# 打包时随 payload 解压到 _MEIPASS 根目录，运行时由 desktop 交给 CLR 当 AppDomain 配置。
APP_CONFIG_DEST = "."

# 动态导入的依赖：uvicorn 的 loop/protocol 按字符串挑选，pythonnet/clr_loader 是 .NET 桥。
COLLECT_SUBMODULES = ("uvicorn",)
COLLECT_ALL = ("pythonnet", "clr_loader")

# 构建前清掉旧 exe / spec / 版本资源。用 `se-manager-*` 而不是 `se-manager*`：
# 后者会连 exe 同目录的 se-manager.db 一起删掉，而那是用户数据。
STALE_GLOBS = ("se-manager-*", "version_info.txt")

VERSION_INFO_TEMPLATE = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={quad}, prodvers={quad}, mask=0x3F, flags=0x0,
    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('080404B0', [
        StringStruct('CompanyName', 'se-manager'),
        StringStruct('FileDescription', 'se-manager 本地资源管理器'),
        StringStruct('FileVersion', '{triple}'),
        StringStruct('InternalName', 'se-manager'),
        StringStruct('OriginalFilename', '{exe}'),
        StringStruct('ProductName', 'se-manager'),
        StringStruct('ProductVersion', '{triple}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
"""


def read_version() -> str:
    """从 version.py 读版本号。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    return match.group(1)


def app_version_triple() -> str:
    """取前三段（如 2.6.0），用于 exe 文件名与版本资源。"""
    return ".".join(read_version().split(".")[:3])


DIST_NAME = "se-manager-" + app_version_triple()
EXE_NAME = DIST_NAME + (".exe" if sys.platform == "win32" else "")
EXE_PATH = OUTPUT_DIR / EXE_NAME
RESOURCE_FILE = OUTPUT_DIR / "version_info.txt"


def run(command: list[str], cwd: Path = REPO_ROOT) -> None:
    print("+", " ".join(command))
    env = os.environ.copy()
    # PyInstaller 默认把 bootloader / 解析缓存写进用户目录；受限环境里可能不可写，
    # 也避免构建产物散落到仓库之外。
    env.setdefault("PYINSTALLER_CONFIG_DIR", str(REPO_ROOT / "build" / "pyinstaller-cache"))
    subprocess.run(command, cwd=cwd, check=True, env=env)


def ensure_pyinstaller() -> None:
    if importlib.util.find_spec("PyInstaller") is None:
        raise SystemExit(
            "未安装 PyInstaller，请先运行: "
            'backend/.venv/Scripts/python -m pip install -e "backend[packaging]"'
        )


def ensure_icon() -> None:
    """exe 图标缺失时 PyInstaller 会静默用默认图标，提前报错更好排查。"""
    if sys.platform == "win32" and not ICON.is_file():
        raise SystemExit(
            f"缺少图标文件: {ICON}\n请运行 python packaging/icons/make_icons.py 重新生成"
        )


def ensure_app_config() -> None:
    """中文路径下能否加载 pythonnet / WebView2 程序集取决于这份 .NET 配置。"""
    if not APP_CONFIG.is_file():
        raise SystemExit(f"缺少 .NET 配置模板: {APP_CONFIG}")
    if "loadFromRemoteSources" not in APP_CONFIG.read_text(encoding="utf-8"):
        raise SystemExit(
            f"{APP_CONFIG} 必须包含 loadFromRemoteSources（见 packaging/pyinstaller/README.md）"
        )


def build_web(skip: bool) -> None:
    """构建前端产物。直接调 node 跑 Vite，不经过任何包管理器。"""
    if skip:
        if not WEB_DIST.is_dir():
            raise SystemExit(f"--skip-web 需要已存在的前端产物: {WEB_DIST}")
        return
    if not VITE_BIN.is_file():
        raise SystemExit(
            f"缺少 Vite: {VITE_BIN}\n"
            f"请先在 {FRONTEND} 下运行 pnpm install，或传 --skip-web 复用已有产物。"
        )
    # 打包只负责把前端编译出来；类型、格式、测试不在打包路径上。
    run([NODE, str(VITE_BIN), "build"], cwd=FRONTEND)


def write_resource_file() -> Path:
    """生成 Windows 版本资源（资源管理器里能看到文件版本与产品名）。"""
    parts = [*(int(part) for part in app_version_triple().split(".")), 0]
    quad = "(" + ", ".join(str(part) for part in parts[:4]) + ")"
    RESOURCE_FILE.write_text(
        VERSION_INFO_TEMPLATE.format(quad=quad, triple=app_version_triple(), exe=EXE_NAME),
        encoding="utf-8",
    )
    return RESOURCE_FILE


def pyinstaller_command() -> list[str]:
    """onefile 命令：产物是单个 exe，数据文件在启动时解压到 sys._MEIPASS。"""
    sep = os.pathsep
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--noconfirm",
        f"--name={DIST_NAME}",
        f"--distpath={OUTPUT_DIR}",
        f"--workpath={WORK_DIR}",
        f"--specpath={OUTPUT_DIR}",
        # 前端产物、迁移脚本与 .NET 配置都在 payload 里，运行时按相对路径取。
        f"--add-data={WEB_DIST}{sep}web",
        f"--add-data={MIGRATIONS}{sep}migrations",
        f"--add-data={APP_CONFIG}{sep}{APP_CONFIG_DEST}",
    ]
    command += [f"--collect-submodules={name}" for name in COLLECT_SUBMODULES]
    command += [f"--collect-all={name}" for name in COLLECT_ALL]
    if sys.platform == "win32":
        # 用窗口子系统编译：双击不会弹出 cmd 黑框。启动失败由 desktop 弹窗提示；
        # 从终端跑 --serve 时由 desktop.attach_parent_console() 挂到父控制台继续输出。
        command += ["--windowed", f"--version-file={RESOURCE_FILE}", f"--icon={ICON}"]
    command.append(str(LAUNCHER))
    return command


def process_integrity_rid() -> int | None:
    """当前进程的完整性级别 RID（0x1000 Low / 0x2000 Medium）；读不到时返回 None。"""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.GetTokenInformation.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x0008, ctypes.byref(token)):
        return None
    try:
        size = wintypes.DWORD()
        # TokenIntegrityLevel = 25，缓冲区以 SID_AND_ATTRIBUTES 开头。
        advapi32.GetTokenInformation(token, 25, None, 0, ctypes.byref(size))
        buffer = ctypes.create_string_buffer(size.value)
        if not advapi32.GetTokenInformation(token, 25, buffer, size.value, ctypes.byref(size)):
            return None
        sid = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]
        count = ctypes.cast(sid + 1, ctypes.POINTER(ctypes.c_ubyte))[0]
        if count == 0:
            return None
        sub_authorities = ctypes.cast(sid + 8, ctypes.POINTER(ctypes.c_uint32))
        return int(sub_authorities[count - 1])
    finally:
        kernel32.CloseHandle(token)


def ensure_medium_integrity() -> None:
    """打包进程必须是 Medium，否则它无权把产物升回 Medium，会产出双击无反应的 exe。"""
    rid = process_integrity_rid()
    if rid is None or rid >= 0x2000:
        return
    raise SystemExit(
        "打包进程运行在 Low 完整性级别，无法把产物标回 Medium，生成的 exe 双击会无反应。\n"
        "请先在普通 PowerShell 执行（只需一次）：\n"
        f'  icacls "{sys.executable}" /setintegritylevel Medium\n'
        f'  icacls "{OUTPUT_DIR}" /setintegritylevel Medium\n'
        "然后重新运行 python packaging/pyinstaller/build.py。详见 packaging/pyinstaller/README.md。"
    )


def normalize_integrity_label(path: Path) -> None:
    """把产物从构建目录继承的 Low 完整性级别改回 Medium（Windows）。

    带 Low 标签的目录（例如 DSH 沙箱工作区）里构建出的 exe 会继承 Low；
    双击后进程以低完整性运行，无法写入 %TEMP% 与普通用户目录，
    onefile 解包直接失败（Error, failed to open ... for writing），表现为“双击无反应”。
    失败必须让构建失败：否则分发出一个打不开的 exe 更难排查。
    """
    if sys.platform != "win32":
        return
    result = subprocess.run(
        ["icacls", str(path), "/setintegritylevel", "Medium"],
        capture_output=True,
        check=False,
    )
    if result.returncode == 0:
        return
    detail = result.stderr.decode("mbcs", errors="replace").strip()
    raise SystemExit(
        "无法把 exe 的完整性级别设为 Medium，产物不能分发。\n"
        f"{detail}\n"
        f'请在普通 PowerShell 执行: icacls "{path}" /setintegritylevel Medium'
    )


def cleanup_stale() -> None:
    """清掉旧 exe / spec / 版本资源，保留 exe 同目录的用户数据库。"""
    if not OUTPUT_DIR.is_dir():
        return
    for pattern in STALE_GLOBS:
        for path in sorted(OUTPUT_DIR.glob(pattern)):
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError as exc:
                raise SystemExit(
                    f"旧产物被占用，无法清理: {path}\n"
                    f"请先关闭正在运行的程序"
                    f"（或执行 taskkill /IM {EXE_NAME} /T /F）后重新构建。"
                ) from exc


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="构建 se-manager 单文件桌面程序")
    parser.add_argument("--skip-web", action="store_true", help="复用已有 frontend/dist")
    args = parser.parse_args(argv)

    ensure_medium_integrity()
    ensure_pyinstaller()
    ensure_icon()
    ensure_app_config()
    build_web(args.skip_web)
    cleanup_stale()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_resource_file()
    run(pyinstaller_command())

    if not EXE_PATH.is_file():
        raise SystemExit(f"未找到可执行文件: {EXE_PATH}")
    normalize_integrity_label(EXE_PATH)
    size_mb = EXE_PATH.stat().st_size / (1024 * 1024)

    print()
    print(f"产物: {EXE_PATH}（{size_mb:.1f} MB）")
    print("运行: 双击该 exe；数据库写在 exe 同目录，中文路径可直接使用")
    print("排查: 命令行加 --serve 只起服务（默认 8765，SE_MANAGER_PORT 可改）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
