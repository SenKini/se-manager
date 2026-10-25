"""本地文件/目录选择端点：供前端「选择文件」「浏览」按钮取回绝对路径。"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from se_manager.core.errors import AppError
from se_manager.core.filedialog import FileDialogUnavailable, pick_directory, pick_file

router = APIRouter(prefix="/files", tags=["files"])


class PickFileRequest(BaseModel):
    title: str = Field(default="选择文件", max_length=100)
    filter_label: str = Field(default="所有文件", max_length=50)
    filter_pattern: str = Field(default="*.*", max_length=200, pattern=r"^[A-Za-z0-9*._; -]+$")
    initial_dir: str | None = Field(default=None, max_length=1000)


class PickFileResponse(BaseModel):
    path: str | None


class PickDirRequest(BaseModel):
    title: str = Field(default="选择目录", max_length=100)


class FileDialogError(AppError):
    code = "file_dialog_unavailable"
    status_code = 501


@router.post("/pick")
def pick(payload: PickFileRequest) -> PickFileResponse:
    try:
        selected = pick_file(
            title=payload.title,
            filter_label=payload.filter_label,
            filter_pattern=payload.filter_pattern,
            initial_dir=payload.initial_dir,
        )
    except FileDialogUnavailable as exc:
        raise FileDialogError(str(exc)) from exc
    return PickFileResponse(path=str(selected) if selected is not None else None)


@router.post("/pick-dir")
def pick_dir(payload: PickDirRequest) -> PickFileResponse:
    try:
        selected = pick_directory(title=payload.title)
    except FileDialogUnavailable as exc:
        raise FileDialogError(str(exc)) from exc
    return PickFileResponse(path=str(selected) if selected is not None else None)
