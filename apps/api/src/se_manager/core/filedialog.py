"""Windows 原生文件/目录选择对话框（comdlg32.GetOpenFileNameW、shell32.SHBrowseForFolderW）。

桌面形态下后端与应用同进程，由前端「选择文件」按钮触发：后端弹出系统对话框，
把用户选中的绝对路径回填到表单。仅 Windows 可用，其它平台抛 FileDialogUnavailable。
"""

from __future__ import annotations

import ctypes
import sys
import threading
from pathlib import Path

_MAX_PATH = 4096

_OFN_NOCHANGEDIR = 0x00000008
_OFN_PATHMUSTEXIST = 0x00000800
_OFN_FILEMUSTEXIST = 0x00001000
_OFN_EXPLORER = 0x00080000

_BIF_RETURNONLYFSDIRS = 0x00000001
_BIF_EDITBOX = 0x00000010
_BIF_NEWDIALOGSTYLE = 0x00000040
_BIF_USENEWUI = _BIF_NEWDIALOGSTYLE | _BIF_EDITBOX


class FileDialogUnavailable(RuntimeError):
    """当前环境没有可用的原生文件选择对话框。"""


class _OpenFileName(ctypes.Structure):
    """OPENFILENAMEW 结构体（字段顺序与 Win32 头文件一致）。"""

    _fields_ = [
        ("lStructSize", ctypes.c_uint32),
        ("hwndOwner", ctypes.c_void_p),
        ("hInstance", ctypes.c_void_p),
        ("lpstrFilter", ctypes.c_wchar_p),
        ("lpstrCustomFilter", ctypes.c_wchar_p),
        ("nMaxCustFilter", ctypes.c_uint32),
        ("nFilterIndex", ctypes.c_uint32),
        ("lpstrFile", ctypes.c_wchar_p),
        ("nMaxFile", ctypes.c_uint32),
        ("lpstrFileTitle", ctypes.c_wchar_p),
        ("nMaxFileTitle", ctypes.c_uint32),
        ("lpstrInitialDir", ctypes.c_wchar_p),
        ("lpstrTitle", ctypes.c_wchar_p),
        ("Flags", ctypes.c_uint32),
        ("nFileOffset", ctypes.c_uint16),
        ("nFileExtension", ctypes.c_uint16),
        ("lpstrDefExt", ctypes.c_wchar_p),
        ("lCustData", ctypes.c_ssize_t),
        ("lpfnHook", ctypes.c_void_p),
        ("lpTemplateName", ctypes.c_wchar_p),
        ("pvReserved", ctypes.c_void_p),
        ("dwReserved", ctypes.c_uint32),
        ("FlagsEx", ctypes.c_uint32),
    ]


def build_filter(label: str, pattern: str) -> str:
    """拼 OPENFILENAMEW 需要的双 NUL 结尾过滤器字符串。"""
    return f"{label} ({pattern})\0{pattern}\0\0"


def pick_file(
    *,
    title: str = "选择文件",
    filter_label: str = "所有文件",
    filter_pattern: str = "*.*",
    initial_dir: str | Path | None = None,
) -> Path | None:
    """弹出系统打开对话框；用户取消返回 None。"""
    if sys.platform != "win32":
        raise FileDialogUnavailable("当前平台不支持原生文件选择对话框")

    result: Path | None = None
    failure: BaseException | None = None

    def work() -> None:
        nonlocal result, failure
        try:
            result = _show_dialog(title, filter_label, filter_pattern, initial_dir)
        except BaseException as exc:  # 原样抛回调用线程
            failure = exc

    # 对话框必须运行在有消息循环的线程里；HTTP 请求线程不保证，单开一条。
    thread = threading.Thread(target=work, name="se-manager-file-dialog", daemon=True)
    thread.start()
    thread.join()
    if failure is not None:
        raise failure
    return result


def _show_dialog(
    title: str,
    filter_label: str,
    filter_pattern: str,
    initial_dir: str | Path | None,
) -> Path | None:
    comdlg32 = ctypes.WinDLL("comdlg32")
    ole32 = ctypes.WinDLL("ole32")
    comdlg32.GetOpenFileNameW.argtypes = [ctypes.POINTER(_OpenFileName)]
    comdlg32.GetOpenFileNameW.restype = ctypes.c_int32
    comdlg32.CommDlgExtendedError.argtypes = []
    comdlg32.CommDlgExtendedError.restype = ctypes.c_uint32
    ole32.CoInitialize(None)
    try:
        buffer = ctypes.create_unicode_buffer(_MAX_PATH)
        spec = _OpenFileName()
        spec.lStructSize = ctypes.sizeof(_OpenFileName)
        # 不挂 hwndOwner：实测拿前台窗口（属于其它进程）当 owner 会让
        # GetOpenFileNameW 直接失败（CommDlgExtendedError=65535），不设 owner 才正常。
        spec.hwndOwner = None
        spec.lpstrFilter = build_filter(filter_label, filter_pattern)
        spec.lpstrFile = ctypes.cast(buffer, ctypes.c_wchar_p)
        spec.nMaxFile = _MAX_PATH
        spec.lpstrTitle = title
        spec.lpstrInitialDir = str(initial_dir) if initial_dir else None
        spec.Flags = _OFN_EXPLORER | _OFN_FILEMUSTEXIST | _OFN_PATHMUSTEXIST | _OFN_NOCHANGEDIR

        opened = comdlg32.GetOpenFileNameW(ctypes.byref(spec))
        if not opened:
            error_code = comdlg32.CommDlgExtendedError()
            if error_code:
                raise FileDialogUnavailable(f"文件选择对话框调用失败（错误码 {error_code}）")
            return None

        selected = buffer.value.strip()
        return Path(selected) if selected else None
    finally:
        ole32.CoUninitialize()


class _BrowseInfo(ctypes.Structure):
    """BROWSEINFOW 结构体（SHBrowseForFolderW 用）。"""

    _fields_ = [
        ("hwndOwner", ctypes.c_void_p),
        ("pidlRoot", ctypes.c_void_p),
        ("pszDisplayName", ctypes.c_void_p),
        ("lpszTitle", ctypes.c_wchar_p),
        ("ulFlags", ctypes.c_uint),
        ("lpfn", ctypes.c_void_p),
        ("lParam", ctypes.c_ssize_t),
        ("iImage", ctypes.c_int),
    ]


def pick_directory(*, title: str = "选择目录") -> Path | None:
    """弹出系统「浏览文件夹」对话框；用户取消返回 None。"""
    if sys.platform != "win32":
        raise FileDialogUnavailable("当前平台不支持原生目录选择对话框")

    result: Path | None = None
    failure: BaseException | None = None

    def work() -> None:
        nonlocal result, failure
        try:
            result = _show_directory_dialog(title)
        except BaseException as exc:  # 原样抛回调用线程
            failure = exc

    thread = threading.Thread(target=work, name="se-manager-dir-dialog", daemon=True)
    thread.start()
    thread.join()
    if failure is not None:
        raise failure
    return result


def _show_directory_dialog(title: str) -> Path | None:
    shell32 = ctypes.WinDLL("shell32")
    ole32 = ctypes.WinDLL("ole32")
    shell32.SHBrowseForFolderW.argtypes = [ctypes.POINTER(_BrowseInfo)]
    shell32.SHBrowseForFolderW.restype = ctypes.c_void_p
    shell32.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    shell32.SHGetPathFromIDListW.restype = ctypes.c_int
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    ole32.CoInitialize(None)
    try:
        display = ctypes.create_unicode_buffer(_MAX_PATH)
        info = _BrowseInfo()
        # 与文件对话框一致，不挂 hwndOwner（见 _show_dialog 的说明）。
        info.hwndOwner = None
        info.pszDisplayName = ctypes.cast(display, ctypes.c_void_p)
        info.lpszTitle = title
        info.ulFlags = _BIF_RETURNONLYFSDIRS | _BIF_USENEWUI
        pidl = shell32.SHBrowseForFolderW(ctypes.byref(info))
        if not pidl:
            return None
        try:
            buffer = ctypes.create_unicode_buffer(_MAX_PATH)
            copied = shell32.SHGetPathFromIDListW(pidl, ctypes.cast(buffer, ctypes.c_void_p))
            if not copied:
                raise FileDialogUnavailable("目录选择对话框没有返回可用路径")
            selected = buffer.value.strip()
            return Path(selected) if selected else None
        finally:
            ole32.CoTaskMemFree(pidl)
    finally:
        ole32.CoUninitialize()
