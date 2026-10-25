"""导入导出的领域模型：三类对象的列定义、模式与表头规则（R-051–R-055）。"""

from __future__ import annotations

from dataclasses import dataclass

KIND_RESOURCE = "resource"
KIND_DOWNLOAD = "download"
KIND_AUTHOR = "author"
KINDS: tuple[str, ...] = (KIND_RESOURCE, KIND_DOWNLOAD, KIND_AUTHOR)
KIND_LABELS = {KIND_RESOURCE: "资源", KIND_DOWNLOAD: "下载记录", KIND_AUTHOR: "作者"}

MODE_INCREMENTAL = "incremental"
MODE_OVERWRITE = "overwrite"
MODES: tuple[str, ...] = (MODE_INCREMENTAL, MODE_OVERWRITE)
MODE_LABELS = {MODE_INCREMENTAL: "增量", MODE_OVERWRITE: "覆盖"}

EXTRA_PREFIX = "扩展:"
RESOURCE_EXTRA_SEPARATOR = "|"


@dataclass(frozen=True, slots=True)
class Column:
    key: str
    header: str
    required: bool = False

    @property
    def display_header(self) -> str:
        return f"{self.header}*" if self.required else self.header


RESOURCE_COLUMNS: tuple[Column, ...] = (
    Column("code", "编号"),
    Column("title", "标题", required=True),
    Column("alias", "别名"),
    Column("type", "类型"),
    Column("author", "作者"),
    Column("correction", "修正情况"),
    Column("date", "日期"),
    Column("file_path", "文件路径"),
    Column("cover_path", "封面路径"),
    Column("remark", "备注"),
    Column("parent_code", "父资源编号"),
)

DOWNLOAD_COLUMNS: tuple[Column, ...] = (
    Column("url", "链接", required=True),
    Column("author", "作者"),
    Column("type", "类型"),
    Column("date", "日期"),
    Column("unzip_code", "解压码"),
    Column("extraction_code", "提取码"),
    Column("status", "状态"),
    Column("remark", "备注"),
    Column("path", "已下载路径"),
)

AUTHOR_COLUMNS: tuple[Column, ...] = (
    Column("name", "名称", required=True),
    Column("favorite_status", "收藏状态"),
    Column("deadline", "截至日期"),
    Column("remark", "备注"),
    Column("types", "类型"),
)

COLUMNS_BY_KIND = {
    KIND_RESOURCE: RESOURCE_COLUMNS,
    KIND_DOWNLOAD: DOWNLOAD_COLUMNS,
    KIND_AUTHOR: AUTHOR_COLUMNS,
}

EXAMPLES = {
    KIND_RESOURCE: (
        "COMIC_000001",
        "示例漫画",
        "别名",
        "漫画",
        "某作者",
        "无修",
        "2024-01-01",
        "",
        "",
        "备注",
        "",
    ),
    KIND_DOWNLOAD: (
        "https://example.com/file.zip",
        "某作者",
        "动画",
        "2024-01-01",
        "1234",
        "abcd",
        "待下载",
        "备注",
        "",
    ),
    KIND_AUTHOR: ("示例作者", "601", "2024-12-31", "备注", "漫画、动画"),
}


class ImportValidationError(ValueError):
    """表头或行数据不合法，由用例层转成 400。"""


class ImportFileError(ValueError):
    """上传内容不是可读的 xlsx。"""


def normalize_kind(raw: object) -> str:
    kind = str(raw or "").strip()
    if kind not in KINDS:
        raise ImportValidationError(f"未知的导入类型: {kind or '（空）'}")
    return kind


def normalize_mode(raw: object) -> str:
    mode = str(raw or "").strip() or MODE_INCREMENTAL
    if mode not in MODES:
        raise ImportValidationError(f"未知的导入模式: {mode}")
    return mode


def normalize_header(text: object) -> str:
    """表头归一：去空白、去必填星号，忽略 BOM。"""
    value = "" if text is None else str(text)
    return value.replace("\ufeff", "").strip().rstrip("*").strip()


def header_map(header_row: tuple[str, ...], columns: tuple[Column, ...]) -> dict[str, int]:
    """按表头名定位列；列序任意，多余列忽略，缺列视为空（R-052）。"""
    mapping: dict[str, int] = {}
    known = {normalize_header(column.header): column.key for column in columns}
    for index, raw in enumerate(header_row):
        key = known.get(normalize_header(raw))
        if key is not None and key not in mapping:
            mapping[key] = index
    missing = [column.header for column in columns if column.required and column.key not in mapping]
    if missing:
        raise ImportValidationError("缺少必填列：" + "、".join(missing))
    return mapping


def extra_header(label: str) -> str:
    return f"{EXTRA_PREFIX}{label}"


def extra_label(header: str) -> str | None:
    text = normalize_header(header)
    if not text.startswith(EXTRA_PREFIX):
        return None
    return text[len(EXTRA_PREFIX) :].strip() or None
