"""下载记录领域模型：状态只有「未下载 / 已下载」，不记录路径、不参与归档（R-023）。"""

from __future__ import annotations

import re
from datetime import datetime

STATUS_UNDOWNLOADED = 101
STATUS_DOWNLOADED = 102
STATUS_IDS = frozenset({STATUS_UNDOWNLOADED, STATUS_DOWNLOADED})
STATUS_LABELS = {
    STATUS_UNDOWNLOADED: "未下载",
    STATUS_DOWNLOADED: "已下载",
}
STATUS_KEYS = {
    STATUS_UNDOWNLOADED: "undownloaded",
    STATUS_DOWNLOADED: "downloaded",
}

MAX_URL_LENGTH = 2000
MAX_AUTHOR_LENGTH = 100
MAX_CODE_LENGTH = 100
MAX_REMARK_LENGTH = 1000
DATE_FORMAT = "%Y-%m-%d"

_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class DownloadValidationError(ValueError):
    """下载记录字段或状态不合法，由用例层转成 400。"""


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


def normalize_status(value: object, *, default: int | None = STATUS_UNDOWNLOADED) -> int:
    """状态只有未下载（101）与已下载（102）；给 default=None 时缺值直接报错。"""
    if value is None or value == "":
        if default is None:
            raise DownloadValidationError("下载状态不能为空")
        return default
    status = int(str(value))
    if status not in STATUS_IDS:
        raise DownloadValidationError("下载状态必须是 101（未下载）或 102（已下载）")
    return status
