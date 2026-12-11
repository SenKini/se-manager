"""把领域列定义翻译成 xlsx 布局：表头、下拉选项、说明行（模板与导出共用）。"""

from __future__ import annotations

from collections.abc import Sequence

from se_manager.core import xlsx as core_xlsx
from se_manager.features.impexp.application import lookups
from se_manager.features.impexp.domain import models

MAX_DROPDOWN_VALUES = 500
_OPTIONS_NOTE_LIMIT = 240


def sheet_bytes(
    kind: str,
    rows: Sequence[Sequence[object]],
    *,
    lookups_obj: lookups.Lookups,
    extra_labels: Sequence[str] = (),
    notes: bool = False,
) -> bytes:
    columns = models.COLUMNS_BY_KIND[kind]
    headers = [column.display_header for column in columns]
    headers.extend(models.extra_header(label) for label in extra_labels)
    dropdowns, option_notes = _dropdowns(columns, lookups_obj)
    return core_xlsx.table_bytes(
        models.KIND_LABELS[kind],
        headers,
        rows,
        dropdowns=dropdowns,
        notes=_notes(kind, columns, option_notes) if notes else None,
        note_headers=models.NOTE_HEADERS,
    )


def _dropdowns(
    columns: tuple[models.Column, ...], lookups_obj: lookups.Lookups
) -> tuple[dict[int, tuple[str, ...]], dict[str, str]]:
    dropdowns: dict[int, tuple[str, ...]] = {}
    notes: dict[str, str] = {}
    for index, column in enumerate(columns):
        if not column.is_reference:
            continue
        index_obj = lookups_obj.ref(column.source)
        options = index_obj.options() if index_obj is not None else ()
        if column.dropdown and 0 < len(options) <= MAX_DROPDOWN_VALUES:
            dropdowns[index] = options
            notes[column.key] = _options_text(options)
        elif options:
            notes[column.key] = f"共 {len(options)} 个可选值，未内嵌下拉，请填写名称或 id"
    return dropdowns, notes


def _options_text(options: Sequence[str]) -> str:
    joined = "、".join(options)
    if len(joined) <= _OPTIONS_NOTE_LIMIT:
        return joined
    return joined[:_OPTIONS_NOTE_LIMIT] + "…"


def _notes(
    kind: str,
    columns: tuple[models.Column, ...],
    option_notes: dict[str, str],
) -> list[tuple[str, str, str, str, str, str]]:
    rows: list[tuple[str, str, str, str, str, str]] = []
    for column in columns:
        rows.append(
            (
                column.display_header,
                "必填" if column.required else "可选",
                models.COLUMN_KIND_LABELS.get(column.kind, column.kind),
                column.example,
                column.note,
                option_notes.get(column.key, ""),
            )
        )
    for label, text in (*models.COMMON_NOTES, *models.KIND_NOTES[kind]):
        rows.append((label, "说明", "—", "", text, ""))
    return rows
