"""导入导出的领域模型：四类表格的列定义、模式与表头规则（R-051–R-055）。

列定义同时服务模板、导出、预检与下拉选项：`kind` 决定读取时怎么解析，
`source` 决定引用哪张下拉表，`guard` 决定数字列要不要提醒「前导零可能丢了」。
"""

from __future__ import annotations

from dataclasses import dataclass

KIND_RESOURCE = "resource"
KIND_DOWNLOAD = "download"
KIND_AUTHOR = "author"
KIND_ARCHIVE = "archive"
DB_KINDS: tuple[str, ...] = (KIND_RESOURCE, KIND_DOWNLOAD, KIND_AUTHOR)
KINDS: tuple[str, ...] = (*DB_KINDS, KIND_ARCHIVE)
KIND_LABELS = {
    KIND_RESOURCE: "资源",
    KIND_DOWNLOAD: "下载记录",
    KIND_AUTHOR: "作者",
    KIND_ARCHIVE: "归档清单",
}

MODE_INCREMENTAL = "incremental"
MODE_OVERWRITE = "overwrite"
MODES: tuple[str, ...] = (MODE_INCREMENTAL, MODE_OVERWRITE)
MODE_LABELS = {MODE_INCREMENTAL: "增量", MODE_OVERWRITE: "覆盖"}

EXTRA_PREFIX = "扩展:"

KIND_TEXT = "text"
KIND_DATE = "date"
KIND_REF = "ref"
KIND_REFS = "refs"
COLUMN_KIND_LABELS = {
    KIND_TEXT: "文本",
    KIND_DATE: "日期",
    KIND_REF: "引用（名称或 id）",
    KIND_REFS: "引用多值（名称或 id）",
}

SOURCE_RESOURCE_TYPE = "resource_type"
SOURCE_AUTHOR = "author"
SOURCE_CORRECTION = "correction"
SOURCE_FAVORITE_STATUS = "favorite_status"
SOURCE_DOWNLOAD_STATUS = "download_status"
SOURCE_AUTHOR_TYPE = "author_type"


@dataclass(frozen=True, slots=True)
class Column:
    key: str
    header: str
    required: bool = False
    kind: str = KIND_TEXT
    source: str | None = None
    example: str = ""
    note: str = ""
    dropdown: bool = True
    guard: bool = False

    @property
    def display_header(self) -> str:
        return f"{self.header}*" if self.required else self.header

    @property
    def is_reference(self) -> bool:
        return self.kind in (KIND_REF, KIND_REFS)


RESOURCE_COLUMNS: tuple[Column, ...] = (
    Column("code", "编号", example="COMIC_000001", note="留空自动分配；填了则按编号更新已有资源", guard=True),
    Column("title", "标题", required=True, example="示例漫画", note="必填"),
    Column("alias", "别名", example="别名"),
    Column(
        "type",
        "类型",
        kind=KIND_REF,
        source=SOURCE_RESOURCE_TYPE,
        example="漫画",
        note="可填类型名称、key 或 id；一级资源只能用 201–205；更新时留空沿用原类型",
    ),
    Column(
        "author",
        "作者",
        kind=KIND_REF,
        source=SOURCE_AUTHOR,
        example="某作者",
        note="可填作者名称或 id；不存在的作者会报错",
    ),
    Column(
        "correction",
        "修正情况",
        kind=KIND_REF,
        source=SOURCE_CORRECTION,
        example="无修",
        note="可填名称或 id",
    ),
    Column("date", "日期", kind=KIND_DATE, example="2024-01-01", note="支持 2024-01-01 / 2024/1/1 / 20240101"),
    Column("file_path", "文件路径", note="填了就必须真实存在；建议保持文本格式", guard=True),
    Column("cover_path", "封面路径", note="建议保持文本格式", guard=True),
    Column("remark", "备注"),
    Column(
        "parent_code",
        "父资源编号",
        note="填了就作为该编号资源的二级条目；更新时留空不改变父级",
        dropdown=False,
        guard=True,
    ),
)

DOWNLOAD_COLUMNS: tuple[Column, ...] = (
    Column(
        "url",
        "链接",
        required=True,
        example="https://example.com/file.zip",
        note="必须以 http:// 或 https:// 开头",
        guard=True,
    ),
    Column("author", "作者", example="某作者", note="下载记录的作者是文本，不会匹配作者库"),
    Column(
        "type",
        "类型",
        kind=KIND_REF,
        source=SOURCE_RESOURCE_TYPE,
        example="动画",
        note="可填类型名称、key 或 id",
    ),
    Column("date", "日期", kind=KIND_DATE, example="2024-01-01"),
    Column("unzip_code", "解压码", example="1234", note="建议保持文本格式", guard=True),
    Column("extraction_code", "提取码", example="abcd", note="建议保持文本格式", guard=True),
    Column(
        "status",
        "状态",
        kind=KIND_REF,
        source=SOURCE_DOWNLOAD_STATUS,
        example="未下载",
        note="可填名称或 id（101 / 102）；更新时留空沿用原状态",
    ),
    Column("remark", "备注"),
)

AUTHOR_COLUMNS: tuple[Column, ...] = (
    Column("name", "名称", required=True, example="示例作者", guard=True),
    Column(
        "favorite_status",
        "收藏状态",
        kind=KIND_REF,
        source=SOURCE_FAVORITE_STATUS,
        example="完全",
        note="可填名称或 id（601 / 602 / 603）",
    ),
    Column("deadline", "截至日期", kind=KIND_DATE, example="2024-12-31"),
    Column("remark", "备注"),
    Column(
        "types",
        "类型",
        kind=KIND_REFS,
        source=SOURCE_AUTHOR_TYPE,
        example="漫画、动画",
        note="多个用中文顿号或逗号分隔；可填名称或 id",
    ),
)

ARCHIVE_COLUMNS: tuple[Column, ...] = (
    Column(
        "source_path",
        "来源路径",
        required=True,
        example="D:/归档/示例漫画.zip",
        note="一级条目必填；必须是绝对路径",
        guard=True,
    ),
    Column(
        "parent_path",
        "上级来源路径",
        example="",
        note="二级条目填其上级的来源路径；一级留空",
        guard=True,
    ),
    Column(
        "name",
        "条目名称",
        example="01.mp4",
        note="二级条目在上级目录里的文件名或目录名；不能带斜杠或 Windows 非法字符",
        guard=True,
    ),
    Column("title", "标题", example="示例漫画", note="留空按路径或条目名称自动生成"),
    Column("alias", "别名"),
    Column(
        "type",
        "类型",
        kind=KIND_REF,
        source=SOURCE_RESOURCE_TYPE,
        example="漫画",
        note="一级用 201–205；二级可填剧集等下级类型",
    ),
    Column(
        "author",
        "作者",
        kind=KIND_REF,
        source=SOURCE_AUTHOR,
        example="某作者",
        note="可填作者名称或 id",
    ),
    Column(
        "correction",
        "修正情况",
        kind=KIND_REF,
        source=SOURCE_CORRECTION,
        example="无修",
        note="可填名称或 id",
    ),
    Column("date", "日期", kind=KIND_DATE, example="2024-01-01"),
    Column("remark", "备注"),
    Column("cover_path", "封面路径", note="绝对路径；建议保持文本格式", guard=True),
)

COLUMNS_BY_KIND = {
    KIND_RESOURCE: RESOURCE_COLUMNS,
    KIND_DOWNLOAD: DOWNLOAD_COLUMNS,
    KIND_AUTHOR: AUTHOR_COLUMNS,
    KIND_ARCHIVE: ARCHIVE_COLUMNS,
}

NOTE_HEADERS: tuple[str, ...] = ("列名", "是否必填", "取值类型", "示例", "说明", "可选值")

COMMON_NOTES: tuple[tuple[str, str], ...] = (
    ("工作表", "导入只读第一张工作表；请把数据放在第一张表"),
    ("行数上限", "一次最多读取 20,000 行数据；超出请拆分文件"),
    ("列序", "按表头名识别，列序任意；多余列忽略，缺列按空处理"),
    (
        "文本格式",
        "文本列已设为文本格式；从别处粘贴后若变成数字或日期，请以文本方式重新粘贴",
    ),
    (
        "引用列",
        "类型、作者、修正情况、状态既可填名称也可填 id；下拉只做提示，不会阻止手填",
    ),
    ("日期", "支持 2024-01-01、2024/1/1、20240101、2024年1月1日"),
)

KIND_NOTES: dict[str, tuple[tuple[str, str], ...]] = {
    KIND_RESOURCE: (
        ("留空", "更新已有记录时整行覆盖：留空字段大多会清空，类型和父级除外（见下）"),
        ("类型留空", "更新已有记录时沿用库中类型；新资源必须填写类型"),
        ("父资源编号留空", "更新已有记录时不改变父级；新资源为一级资源"),
        ("扩展:字段名", "扩展列的表头写成「扩展:字段标签」；只接受该行资源类型已定义的字段，否则报错"),
        ("同编号多行", "仅覆盖模式合并为一次更新，增量模式视为重复编号"),
        ("覆盖导入", "文件视为全集；文件里子行对应的父级即使不在文件里也会保留，避免级联删除"),
    ),
    KIND_DOWNLOAD: (
        ("留空", "更新已有记录时整行覆盖：留空字段大多会清空，状态除外（见下）"),
        ("状态留空", "更新已有记录时沿用原状态；新建记录落为「未下载」"),
        ("重复链接", "同一份文件里重复的链接按错误处理"),
    ),
    KIND_AUTHOR: (
        ("留空", "更新已有记录时整行覆盖：留空的字段会被清空"),
        ("类型多值", "作者类型可写多个，用中文顿号、逗号或分号分隔"),
    ),
    KIND_ARCHIVE: (
        (
            "行类型",
            "「上级来源路径」留空的行是一级条目；填写了上级路径的行是该上级的二级条目",
        ),
        ("导入影响", "导入只替换确认清单，不会立即归档；归档仍按清单逐条预检后执行"),
        ("一次上限", "一次最多导入/归档 200 条一级条目；更多请分批处理"),
        ("扩展:字段名", "扩展列的表头写成「扩展:字段标签」；只接受该行类型已定义的字段，否则报错"),
    ),
}


class ImportValidationError(ValueError):
    """表头或行数据不合法，由用例层转成 400。"""


class ImportFileError(ValueError):
    """上传内容不是可读的 xlsx。"""


def normalize_kind(raw: object, allowed: tuple[str, ...] = DB_KINDS) -> str:
    kind = str(raw or "").strip()
    if kind not in allowed:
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
    text = normalize_header(header).replace("：", ":", 1)
    if not text.startswith(EXTRA_PREFIX):
        return None
    return text[len(EXTRA_PREFIX) :].strip() or None
