"""下载记录领域模型：状态单向 101→102、链接与已下载路径约束（R-023 / R-024）。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

STATUS_PENDING = 101
STATUS_DOWNLOADED = 102
STATUS_ARCHIVED = 103
STATUS_IDS = frozenset({STATUS_PENDING, STATUS_DOWNLOADED, STATUS_ARCHIVED})
STATUS_LABELS = {
    STATUS_PENDING: "待下载",
    STATUS_DOWNLOADED: "待归档",
    STATUS_ARCHIVED: "已归档",
}

MAX_URL_LENGTH = 2000
MAX_AUTHOR_LENGTH = 100
MAX_CODE_LENGTH = 100
MAX_REMARK_LENGTH = 1000
DATE_FORMAT = "%Y-%m-%d"

_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class DownloadValidationError(ValueError):
    """下载记录字段或状态流转不合法，由用例层转成 400。"""


@dataclass(frozen=True, slots=True)
class DownloadRecord:
    id: int
    url: str
    author: str | None = None
    type_id: int | None = None
    date: str | None = None
    unzip_code: str | None = None
    extraction_code: str | None = None
    download_status_id: int = STATUS_PENDING
    remark: str | None = None
    path: str | None = None


def normalize_url(value: object) -> str:
    url = "" if value is None else str(value).strip()
    if not url:
        raise DownloadValidationError("下载链接不能为空")
    if len(url) > MAX_URL_LENGTH:
        raise DownloadValidationError(f"下载链接不能超过 {MAX_URL_LENGTH} 个字符")
    if not url.startswith(("http://", "https://")):
        raise DownloadValidationError("下载链接必须以 http:// 或 https:// 开头")
    return url


def normalize_text(value: object, *, limit: int, label: str) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if len(text) > limit:
        raise DownloadValidationError(f"{label}不能超过 {limit} 个字符")
    return text


def normalize_date(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if not _DATE_PATTERN.match(text):
        raise DownloadValidationError("日期格式必须是 YYYY-MM-DD")
    try:
        datetime.strptime(text, DATE_FORMAT)
    except ValueError as error:
        raise DownloadValidationError(f"日期不是有效日期: {text}") from error
    return text


def normalize_status(value: object, *, default: int = STATUS_PENDING) -> int:
    if value is None or value == "":
        return default
    status = int(str(value))
    if status not in STATUS_IDS:
        raise DownloadValidationError("下载状态必须是 101（待下载）、102（待归档）或 103（已归档）")
    return status


def normalize_path(value: object) -> str | None:
    """只规范化文本；是否绝对/存在由 validate_downloaded_path 在转 102 时校验。"""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def validate_downloaded_path(value: object) -> str:
    """转「待归档」时路径必填、必须是绝对路径且磁盘上存在（R-024）。"""
    text = normalize_path(value)
    if text is None:
        raise DownloadValidationError("转为「待归档」时必须填写已下载路径")
    path = Path(text)
    if not path.is_absolute():
        raise DownloadValidationError(f"已下载路径必须是绝对路径: {text}")
    if not path.exists():
        raise DownloadValidationError(f"已下载路径在磁盘上不存在: {text}")
    return str(path)


def ensure_transition(current: int, target: int) -> None:
    """只允许 101→102；灰态与回退一律拒绝（归档 102→103 由归档模块负责）。"""
    if target == current:
        return
    if current == STATUS_ARCHIVED:
        raise DownloadValidationError("已归档的记录不能再改变状态")
    if target < current:
        raise DownloadValidationError("下载状态只能单向推进，不能回退")
    if current == STATUS_PENDING and target == STATUS_DOWNLOADED:
        return
    if current == STATUS_DOWNLOADED and target == STATUS_ARCHIVED:
        raise DownloadValidationError("归档请走归档流程，不能直接改状态")
    raise DownloadValidationError("下载状态只能从「待下载」推进为「待归档」")
