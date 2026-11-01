"""构建 Nuitka onefile 单文件桌面程序。

用法：python packaging/nuitka/build.py [--skip-web]
产物：build/nuitka/se-manager-<版本号>.exe（单个 exe，内含前端产物、迁移脚本、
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
OUTPUT_DIR = REPO_ROOT / "build" / "nuitka"
WEB_DIST = REPO_ROOT / "apps" / "web" / "dist"
MIGRATIONS = REPO_ROOT / "apps" / "api" / "migrations"
LAUNCHER = Path(__file__).with_name("launcher.py")
ICON = REPO_ROOT / "packaging" / "icons" / "se-manager.ico"
VERSION_FILE = REPO_ROOT / "apps" / "api" / "src" / "se_manager" / "version.py"
APP_CONFIG = Path(__file__).with_name("windows-app.config")
BUILD_TMP = REPO_ROOT / "build" / "tmp" / "nuitka"

# pywebview 由 Nuitka 内置插件（始终启用）负责，包含 WebView2 加载器等数据文件；
# pythonnet 与 clr_loader 是动态加载的 .NET 桥，需显式纳入。
DOTNET_PACKAGES = ("pythonnet", "clr_loader")

# onefile 默认每次启动都解包到 %TEMP% 的随机目录，启动要几秒。
# cached 模式把解包结果固定到 {TEMP}/se-manager/{VERSION}，第二次启动只做 CRC 校验、
# 不再解压写盘；目录里的 {VERSION} 由 --file-version/--product-version 提供。
ONEFILE_CACHE_SPEC = "{TEMP}/se-manager/{VERSION}"

# 构建前清掉旧 exe、旧便携目录 / zip 与 Nuitka 中间目录。
STALE_GLOBS = ("se-manager-*", "se-manager.dist", "launcher.*")


def read_version() -> str:
    """从 version.py 读版本号。"""
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([0-9.]+)"', text)
    if match is None:
        raise SystemExit(f"无法从 {VERSION_FILE} 读取 __version__")
    return match.group(1)


def app_version() -> str:
    """补成 Nuitka 要求的四段格式。"""
    parts = ([*read_version().split("."), "0", "0", "0", "0"])[:4]
    return ".".join(parts)


def app_version_triple() -> str:
    """取前三段（如 2.5.0），用于 exe 文件名。"""
    return ".".join(read_version().split(".")[:3])


DIST_NAME = "se-manager-" + app_version_triple()
EXE_NAME = DIST_NAME + (".exe" if sys.platform == "win32" else "")
EXE_PATH = OUTPUT_DIR / EXE_NAME
# onefile 会把数据文件解压到子进程 exe 同级；CLR 只读 <exe>.config。
APP_CONFIG_DEST = EXE_NAME + ".config"


def run(command: list[str]) -> None:
    print("+", " ".join(command))
    env = os.environ.copy()
    # 默认把 Nuitka 缓存放在仓库 build/ 下：用户目录在受限环境里可能不可写，
    # 也避免把编译缓存散落到安装目录之外难以清理。
    env.setdefault("NUITKA_CACHE_DIR", str(REPO_ROOT / "build" / "nuitka-cache"))
    # 链接器会把 .tmp 中间文件写进 %TEMP%；受限环境（沙箱、无写权限、被清理）里
    # link.exe 会直接报 LNK1104 无法打开 lnk{...}.tmp，导致 Scons 后端以 Error 1104 退出。
    # 统一把 TMP/TEMP 指到仓库内的 build/tmp/nuitka，构建过程不依赖用户临时目录。
    BUILD_TMP.mkdir(parents=True, exist_ok=True)
    env["TMP"] = str(BUILD_TMP)
    env["TEMP"] = str(BUILD_TMP)
    subprocess.run(command, cwd=REPO_ROOT, check=True, env=env)


def ensure_nuitka() -> None:
    if importlib.util.find_spec("nuitka") is None:
        raise SystemExit(
            "未安装 Nuitka，请先运行: "
            'pip install -e "apps/api[packaging]"（Windows 用 .venv/Scripts/python.exe -m pip）'
        )


def ensure_icon() -> None:
    """exe 图标缺失时 Nuitka 会静默退回默认图标，提前报错更好排查。"""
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
            f"{APP_CONFIG} 必须包含 loadFromRemoteSources（见 packaging/nuitka/README.md）"
        )


def build_web(skip: bool) -> None:
    if skip:
        if not WEB_DIST.is_dir():
            raise SystemExit(f"--skip-web 需要已存在的前端产物: {WEB_DIST}")
        return
    pnpm = "pnpm.cmd" if sys.platform == "win32" else "pnpm"
    run([pnpm, "--dir", "apps/web", "build"])


def nuitka_command() -> list[str]:
    """onefile 命令：产物是单个 exe，.NET 配置作为数据文件解压到 exe 同级。"""
    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--onefile",
        "--assume-yes-for-downloads",
        "--remove-output",
        f"--output-dir={OUTPUT_DIR}",
        f"--output-filename={EXE_NAME}",
        # 目标文件名必须与 onefile 子进程的 exe 同名同目录，CLR 才会读取它；
        # 中文路径下 Assembly.LoadFrom 被判定为远程位置，需要 loadFromRemoteSources 放行。
        f"--include-data-file={APP_CONFIG}={APP_CONFIG_DEST}",
        f"--include-data-dir={WEB_DIST}=web",
        f"--include-data-dir={MIGRATIONS}=migrations",
        "--include-package=se_manager",
        "--include-package=uvicorn",
        "--onefile-cache-mode=cached",
        f"--onefile-tempdir-spec={ONEFILE_CACHE_SPEC}",
        f"--product-version={app_version()}",
        f"--file-version={app_version()}",
    ]
    command += [f"--include-package={name}" for name in DOTNET_PACKAGES]
    if sys.platform == "win32":
        # attach：双击时无控制台；从 cmd/PowerShell 启动时附着到现有控制台，
        # 解包失败或参数错误能在终端里直接看到，而不是“双击没反应”。
        command.append("--windows-console-mode=attach")
        command.append(f"--windows-icon-from-ico={ICON}")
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
        "然后重新运行 pnpm run package。详见 packaging/nuitka/README.md。"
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


def cleanup_legacy() -> None:
    """清掉旧产物与上次中断留下的中间目录；被占用时给出可操作提示。"""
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
    parser.add_argument("--skip-web", action="store_true", help="复用已有 apps/web/dist")
    args = parser.parse_args(argv)

    ensure_medium_integrity()
    ensure_nuitka()
    ensure_icon()
    ensure_app_config()
    build_web(args.skip_web)
    cleanup_legacy()
    run(nuitka_command())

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
