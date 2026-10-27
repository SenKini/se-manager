"""预检上下文：数据库连接 + 库快照 + 本文件里出现过的编号集合（只读）。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from se_manager.features.impexp.application import lookups as lookup_module
from se_manager.features.impexp.application.preflight import common
from se_manager.features.impexp.infrastructure.xlsx import SheetData


@dataclass(slots=True)
class Context:
    conn: sqlite3.Connection
    lookups: lookup_module.Lookups
    file_codes: set[str]


def build(
    conn: sqlite3.Connection, kind: str, sheet: SheetData, mapping: dict[str, int]
) -> Context:
    """一次性取库快照与本文件编号，避免每行都查一次库（I-07 只读）。"""
    return Context(conn, lookup_module.build(conn), common.file_codes(kind, sheet, mapping))
