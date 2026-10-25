"""编号规则：`前缀_六位流水号`，前缀取资源类型 key。"""

from __future__ import annotations

from se_manager.features.resource.domain.models import InvalidCodeError

SERIAL_DIGITS = 6
FALLBACK_PREFIX = "OTHER"


def compose_code(prefix: str, serial: int) -> str:
    if serial < 1:
        raise InvalidCodeError(f"流水号必须为正数: {serial}")
    return f"{prefix}_{serial:0{SERIAL_DIGITS}d}"


def split_code(code: str) -> tuple[str, int]:
    prefix, separator, serial = code.rpartition("_")
    if not separator or not prefix or not serial.isdigit():
        raise InvalidCodeError(f"编号格式不合法: {code}")
    return prefix, int(serial)
