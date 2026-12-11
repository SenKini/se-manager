"""统一表格导入导出：标签/id 映射、日期归一、自动类型提醒与归档清单往返。"""

from __future__ import annotations

import base64
from collections.abc import Iterator
from datetime import datetime
from io import BytesIO
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.xlsx import sheets_bytes, table_bytes
from se_manager.features.archive.domain import models as archive_models

COMIC = 201
ANIME = 203
EPISODE = 606
CORRECTED = 501


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _sheet(headers: list[str], rows: list[list[object]]) -> bytes:
    return sheets_bytes((("导入", headers, rows),))


def test_equals_prefixed_values_are_saved_as_text() -> None:
    content = table_bytes("数据", ["标题"], [["=1+1"]])
    workbook = load_workbook(BytesIO(content), data_only=False)
    cell = workbook.active["A2"]
    assert cell.data_type == "s"
    assert cell.value == "=1+1"
    workbook.close()


@pytest.mark.parametrize("name", ["../evil", "a/b", "C:evil", "a?b", "..."])
def test_archive_child_name_rejects_path_like_values(name: str) -> None:
    with pytest.raises(archive_models.ArchiveValidationError):
        archive_models.normalize_child_name(name)


def _upload(
    client: TestClient, kind: str, content: bytes, *, action: str = "import"
) -> dict[str, Any]:
    response = client.post(
        f"/api/impexp/{action}",
        json={
            "kind": kind,
            "mode": "incremental",
            "content": base64.b64encode(content).decode("ascii"),
        },
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def _author(client: TestClient, name: str) -> dict[str, Any]:
    response = client.post("/api/authors", json={"name": name})
    assert response.status_code == 201, response.text
    return dict(response.json())


def _field(client: TestClient, type_id: int, key: str, label: str) -> dict[str, Any]:
    response = client.post(
        "/api/fields",
        json={"type_id": type_id, "key": key, "label": label, "type": "number"},
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_reference_columns_accept_label_and_id(client: TestClient) -> None:
    author = _author(client, "映射作者")
    content = _sheet(
        ["标题*", "类型", "作者", "修正情况", "日期"],
        [["按 id 导入", 201, author["id"], CORRECTED, "2024/1/2"]],
    )
    result = _upload(client, "resource", content)
    assert result["errors"] == []
    items = client.get("/api/resources").json()["items"]
    detail = client.get(f"/api/resources/{items[0]['id']}").json()
    assert detail["type_id"] == COMIC
    assert detail["author_id"] == author["id"]
    assert detail["correction_id"] == CORRECTED
    assert detail["date"] == "2024-01-02"


def test_download_status_and_author_types_accept_ids(client: TestClient) -> None:
    download = _upload(
        client,
        "download",
        _sheet(["链接*", "状态", "日期"], [["https://example.com/a.zip", 102, "2024/2/3"]]),
    )
    assert download["errors"] == []
    record = client.get("/api/downloads").json()["items"][0]
    assert record["download_status_id"] == 102
    assert record["date"] == "2024-02-03"

    created = _upload(
        client,
        "author",
        _sheet(
            ["名称*", "收藏状态", "截至日期", "类型"],
            [["类型作者", "602", "2024/12/31", "201,203"]],
        ),
    )
    assert created["errors"] == []
    authors = client.get("/api/authors").json()["items"]
    author_id = next(item["id"] for item in authors if item["name"] == "类型作者")
    detail = client.get(f"/api/authors/{author_id}").json()
    assert detail["favorite_status_id"] == 602
    assert detail["deadline"] == "2024-12-31"
    assert {item["id"] for item in detail["types"]} == {COMIC, ANIME}


def test_empty_sheet_is_rejected_instead_of_deleting_everything(client: TestClient) -> None:
    created = client.post("/api/resources", json={"title": "保留", "type_id": COMIC})
    assert created.status_code == 201
    content = _sheet(["标题*", "类型"], [])
    response = client.post(
        "/api/impexp/preflight",
        json={
            "kind": "resource",
            "mode": "overwrite",
            "content": base64.b64encode(content).decode("ascii"),
        },
    )
    assert response.status_code == 400, response.text
    assert "没有数据行" in response.json()["message"]
    assert client.get("/api/resources").json()["total"] == 1


def test_download_blank_status_keeps_existing_value_on_update(client: TestClient) -> None:
    created = client.post(
        "/api/downloads", json={"url": "https://example.com/keep.zip"}
    ).json()
    client.post(
        "/api/downloads/status", json={"ids": [created["id"]], "status_id": 102}
    )
    result = _upload(
        client,
        "download",
        _sheet(["链接*", "状态"], [["https://example.com/keep.zip", None]]),
    )
    assert result["updated"] == 1
    record = client.get("/api/downloads").json()["items"][0]
    assert record["download_status_id"] == 102


def test_excel_auto_conversion_is_reported_without_blocking(client: TestClient) -> None:
    content = _sheet(
        ["编号", "标题*", "类型"],
        [[123456789012, datetime(2024, 1, 2), "漫画"]],
    )
    preview = _upload(client, "resource", content, action="preflight")
    assert preview["errors"] == []
    assert preview["valid"] == 1
    messages = [str(item["message"]) for item in preview["warnings"]]
    assert any("前导零" in message for message in messages)
    assert any("按日期存储" in message for message in messages)
    assert preview["warning_total"] == 2

    result = _upload(client, "resource", content)
    assert result["created"] == 1
    item = client.get("/api/resources").json()["items"][0]
    assert item["title"] == "2024-01-02"


def test_blank_rows_do_not_shift_reported_row_numbers(client: TestClient) -> None:
    content = _sheet(
        ["标题*", "类型", "日期"],
        [[None], [None, "不存在的类型", datetime(2024, 1, 2, 12, 0)]],
    )
    preview = _upload(client, "resource", content, action="preflight")
    assert preview["errors"][0]["row"] == 3
    assert "资源类型不存在" in str(preview["errors"][0]["message"])


@pytest.mark.parametrize(
    "date_text",
    ["2024-01-02", "2024/1/2", "2024.1.2", "20240102", "2024年1月2日", "2024-01-02T12:00:00"],
)
def test_date_formats_are_normalized(client: TestClient, date_text: str) -> None:
    result = _upload(
        client,
        "resource",
        _sheet(["标题*", "类型", "日期"], [["日期格式", "漫画", date_text]]),
    )
    assert result["errors"] == []
    item = client.get("/api/resources").json()["items"][0]
    assert item["date"] == "2024-01-02"


def test_export_has_no_blank_formatted_rows(client: TestClient) -> None:
    client.post("/api/resources", json={"title": "只有一行", "type_id": COMIC})
    response = client.get("/api/impexp/export", params={"kind": "resource"})
    assert response.status_code == 200
    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["资源"]
    assert sheet.max_row == 2
    assert sheet["B2"].value == "只有一行"
    assert sheet.column_dimensions["B"].number_format == "@"


def test_filtered_child_export_keeps_parent_code(client: TestClient) -> None:
    parent = client.post("/api/resources", json={"title": "父动画", "type_id": ANIME})
    assert parent.status_code == 201, parent.text
    parent_body = parent.json()
    child = client.post(
        "/api/resources",
        json={"title": "第一集", "type_id": EPISODE, "parent_id": parent_body["id"]},
    )
    assert child.status_code == 201, child.text

    response = client.get(
        "/api/impexp/export", params={"kind": "resource", "type_id": EPISODE}
    )
    assert response.status_code == 200, response.text
    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["资源"]
    headers = [str(cell.value) for cell in sheet[1]]
    parent_column = headers.index("父资源编号") + 1
    assert sheet.cell(row=2, column=parent_column).value == parent_body["code"]
    workbook.close()

    imported = client.post(
        "/api/impexp/import",
        json={
            "kind": "resource",
            "mode": "overwrite",
            "content": base64.b64encode(response.content).decode("ascii"),
        },
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["deleted"] == 0
    assert client.get(f"/api/resources/{parent_body['id']}").status_code == 200
    assert client.get(f"/api/resources/{child.json()['id']}").status_code == 200


def test_archive_parent_type_must_be_root(client: TestClient) -> None:
    content = _sheet(
        ["来源路径", "标题", "类型"], [["D:/arc/剧集.zip", "剧集", "剧集"]]
    )
    response = client.post(
        "/api/impexp/archive/preflight",
        json={"content": base64.b64encode(content).decode("ascii")},
    )
    assert response.status_code == 200, response.text
    errors = response.json()["errors"]
    assert errors
    assert "一级资源类型" in errors[0]["message"]


def test_archive_sheet_roundtrip_with_children_and_extras(client: TestClient) -> None:
    author = _author(client, "归档作者")
    parent_field = _field(client, COMIC, "episodes", "集数")
    child_field = _field(client, EPISODE, "disc_no", "碟号")
    items = [
        {
            "path": "D:/arc/示例漫画.zip",
            "title": "示例漫画",
            "alias": "别名",
            "type_id": COMIC,
            "author_id": author["id"],
            "correction_id": CORRECTED,
            "date": "2024-01-02",
            "remark": "备注",
            "extras": [{"field_id": parent_field["id"], "value": "12"}],
            "children": [
                {
                    "name": "01.mp4",
                    "title": "第一集",
                    "type_id": EPISODE,
                    "date": "2024-01-03",
                    "extras": [{"field_id": child_field["id"], "value": "1"}],
                }
            ],
        }
    ]
    exported = client.post("/api/impexp/archive/export", json={"items": items})
    assert exported.status_code == 200, exported.text
    workbook = load_workbook(BytesIO(exported.content))
    headers = [str(cell.value) for cell in workbook["归档清单"][1]]
    assert "来源路径*" in headers
    assert "上级来源路径" in headers
    assert "扩展:集数" in headers
    assert "扩展:碟号" in headers

    content = base64.b64encode(exported.content).decode("ascii")
    preflight = client.post("/api/impexp/archive/preflight", json={"content": content})
    assert preflight.status_code == 200, preflight.text
    report = preflight.json()
    assert report["errors"] == []
    assert report["valid"] == 1
    assert report["children"] == 1

    imported = client.post("/api/impexp/archive/import", json={"content": content})
    assert imported.status_code == 200, imported.text
    body = imported.json()
    item = body["items"][0]
    assert item["path"] == "D:/arc/示例漫画.zip"
    assert item["title"] == "示例漫画"
    assert item["type_id"] == COMIC
    assert item["author_id"] == author["id"]
    assert item["correction_id"] == CORRECTED
    assert item["extras"][0]["value"] == "12"
    child = item["children"][0]
    assert child["name"] == "01.mp4"
    assert child["title"] == "第一集"
    assert child["type_id"] == EPISODE
    assert child["extras"][0]["value"] == "1"
    assert client.get("/api/resources").json()["total"] == 0


def test_archive_sheet_accepts_ids_and_label_changes(client: TestClient) -> None:
    author = _author(client, "替换标签作者")
    items = [
        {
            "path": "D:/arc/Label.zip",
            "title": "Label",
            "type_id": COMIC,
            "author_id": author["id"],
            "children": [{"name": "01.mp4", "title": "第一集", "type_id": EPISODE}],
        }
    ]
    exported = client.post("/api/impexp/archive/export", json={"items": items}).content
    workbook = load_workbook(BytesIO(exported))
    sheet = workbook["归档清单"]
    sheet["F2"] = 201
    sheet["G2"] = author["id"]
    sheet["F3"] = 606
    buffer = BytesIO()
    workbook.save(buffer)

    content = base64.b64encode(buffer.getvalue()).decode("ascii")
    imported = client.post("/api/impexp/archive/import", json={"content": content})
    assert imported.status_code == 200, imported.text
    item = imported.json()["items"][0]
    assert item["type_id"] == COMIC
    assert item["author_id"] == author["id"]
    assert item["children"][0]["type_id"] == EPISODE


def test_archive_sheet_reports_child_and_parent_errors(client: TestClient) -> None:
    content = base64.b64encode(
        _sheet(
            ["来源路径", "上级来源路径", "条目名称", "标题", "类型"],
            [
                ["", "D:/arc/不存在.zip", "01.mp4", "孤儿", "剧集"],
                ["D:/arc/重复.zip", "", "", "甲", "漫画"],
                ["D:/arc/重复.zip", "", "", "乙", "漫画"],
                ["D:/arc/目录.zip", "", "", "目录", "动画"],
                ["", "D:/arc/目录.zip", "..\\逃逸.mp4", "坏名字", "剧集"],
            ],
        )
    ).decode("ascii")
    response = client.post("/api/impexp/archive/preflight", json={"content": content})
    assert response.status_code == 200, response.text
    messages = [str(item["message"]) for item in response.json()["errors"]]
    assert any("上级来源路径不存在" in message for message in messages)
    assert any("来源路径重复" in message for message in messages)
    assert any("二级条目名称不合法" in message for message in messages)

    imported = client.post("/api/impexp/archive/import", json={"content": content})
    assert imported.status_code == 400
    assert imported.json()["code"] == "import_invalid"


def test_template_dropdown_and_notes_cover_archive(client: TestClient) -> None:
    _author(client, "模板作者")
    response = client.get("/api/impexp/archive/template")
    assert response.status_code == 200
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ["归档清单", "选项", "说明"]
    assert workbook["选项"].sheet_state == "hidden"
    options = [
        str(value)
        for row in workbook["选项"].iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "模板作者" in options
    notes = [
        str(cell) for row in workbook["说明"].iter_rows(values_only=True) for cell in row
    ]
    assert any("上级来源路径" in text for text in notes)
    assert any("不会立即归档" in text for text in notes)
