"""导入导出接口：模板、导出、预检与增量/覆盖导入（T101-T102）。"""

from __future__ import annotations

import base64
from collections.abc import Iterator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from se_manager import create_app
from se_manager.core.config import Settings
from se_manager.core.xlsx import sheets_bytes

COMIC = 201


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _create(client: TestClient, title: str) -> dict[str, object]:
    response = client.post("/api/resources", json={"title": title, "type_id": COMIC})
    assert response.status_code == 201, response.text
    return dict(response.json())


def _export(client: TestClient, kind: str = "resource", **params: object) -> bytes:
    response = client.get("/api/impexp/export", params={"kind": kind, **params})
    assert response.status_code == 200, response.text
    return response.content


def _upload(
    client: TestClient,
    kind: str,
    content: bytes,
    *,
    mode: str = "incremental",
    action: str = "import",
) -> dict[str, object]:
    payload = {
        "kind": kind,
        "mode": mode,
        "content": base64.b64encode(content).decode("ascii"),
    }
    response = client.post(f"/api/impexp/{action}", json=payload)
    assert response.status_code == 200, response.text
    return dict(response.json())


def _sheet(headers: list[str], rows: list[list[object]]) -> bytes:
    return sheets_bytes((("导入", headers, rows),))


def _headers(content: bytes, sheet: str = "资源") -> list[str]:
    workbook = load_workbook(BytesIO(content), read_only=True)
    values = next(workbook[sheet].iter_rows(values_only=True))
    return [str(value) for value in values]


def test_template_contains_required_headers(client: TestClient) -> None:
    response = client.get("/api/impexp/template", params={"kind": "resource"})
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    workbook = load_workbook(BytesIO(response.content), read_only=True)
    assert workbook.sheetnames == ["资源", "示例与说明"]
    assert "标题*" in _headers(response.content)
    notes = [
        str(cell) for row in workbook["示例与说明"].iter_rows(values_only=True) for cell in row
    ]
    assert any("留空" in text for text in notes)
    assert any("整行覆盖" in text for text in notes)


def test_resource_export_import_roundtrip_with_extras(client: TestClient) -> None:
    field = client.post(
        "/api/fields", json={"type_id": COMIC, "key": "episodes", "label": "集数", "type": "number"}
    )
    assert field.status_code == 201, field.text
    field_id = field.json()["id"]
    created = client.post(
        "/api/resources",
        json={
            "title": "海底两万里",
            "type_id": COMIC,
            "extras": [{"field_id": field_id, "value": "12"}],
        },
    ).json()
    exported = _export(client)
    assert "扩展:集数" in _headers(exported)

    assert client.post("/api/resources/delete", json={"ids": [created["id"]]}).status_code == 200
    preview = _upload(client, "resource", exported, action="preflight")
    assert preview["errors"] == []
    assert preview["valid"] == 1

    result = _upload(client, "resource", exported)
    assert result["created"] == 1
    items = client.get("/api/resources").json()["items"]
    assert [item["title"] for item in items] == ["海底两万里"]
    detail = client.get(f"/api/resources/{items[0]['id']}").json()
    assert detail["extras"][0]["value"] == "12"


def test_incremental_updates_existing_by_code(client: TestClient) -> None:
    created = _create(client, "旧标题")
    content = _sheet(
        ["编号", "标题*", "类型", "多余列"],
        [[created["code"], "新标题", "漫画", "忽略"]],
    )
    result = _upload(client, "resource", content)
    assert result["updated"] == 1
    assert result["created"] == 0
    detail = client.get(f"/api/resources/{created['id']}").json()
    assert detail["title"] == "新标题"


def test_missing_required_column_is_rejected(client: TestClient) -> None:
    payload = {
        "kind": "resource",
        "content": base64.b64encode(_sheet(["编号", "别名"], [["X", "Y"]])).decode("ascii"),
    }
    response = client.post("/api/impexp/preflight", json=payload)
    assert response.status_code == 400, response.text
    assert response.json()["code"] == "import_invalid"
    assert "标题" in response.json()["message"]


def test_duplicate_key_in_file_is_reported(client: TestClient) -> None:
    content = _sheet(
        ["标题*", "类型", "名称"],
        [["甲", "漫画", "作者A"], ["乙", "漫画", "作者A"]],
    )
    author_content = _sheet(
        ["名称*", "收藏状态", "类型"], [["作者A", "601", "漫画"], ["作者A", "601", "动画"]]
    )
    preview = _upload(client, "author", author_content, action="preflight")
    assert preview["errors"]
    assert "文件内重复" in str(preview["errors"][0]["message"])
    resource_preview = _upload(client, "resource", content, action="preflight")
    assert resource_preview["errors"] == []


def test_incremental_rejects_duplicate_code_in_file(client: TestClient) -> None:
    """增量模式下同编号多行直接报错，且整批不写库（D-04）。"""
    created = _create(client, "旧标题")
    content = _sheet(
        ["编号", "标题*", "类型"],
        [[created["code"], "甲", "漫画"], [created["code"], "乙", "漫画"]],
    )

    preview = _upload(client, "resource", content, action="preflight")
    assert f"编号 {created['code']} 重复" in str(preview["errors"][0]["message"])

    response = client.post(
        "/api/impexp/import",
        json={
            "kind": "resource",
            "mode": "incremental",
            "content": base64.b64encode(content).decode("ascii"),
        },
    )
    assert response.status_code == 400
    detail = client.get(f"/api/resources/{created['id']}").json()
    assert detail["title"] == "旧标题"


def test_overwrite_merges_same_code_rows(client: TestClient) -> None:
    """覆盖模式下同编号多行合并成一次更新：后出现的行覆盖先出现的字段。"""
    created = _create(client, "原标题")
    content = _sheet(
        ["编号", "标题*", "类型", "别名"],
        [[created["code"], "第一次", "漫画", None], [created["code"], "第二次", "漫画", "别名B"]],
    )

    preview = _upload(client, "resource", content, mode="overwrite", action="preflight")
    assert preview["errors"] == []
    assert preview["valid"] == 1

    result = _upload(client, "resource", content, mode="overwrite")
    assert result["updated"] == 1
    assert result["created"] == 0
    items = client.get("/api/resources").json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "第二次"
    assert items[0]["alias"] == "别名B"


def test_overwrite_backs_up_and_deletes_missing(client: TestClient) -> None:
    _create(client, "保留")
    removed = _create(client, "待删除")
    content = _sheet(["标题*", "类型"], [["保留", "漫画"]])
    result = _upload(client, "resource", content, mode="overwrite")
    assert result["deleted"] >= 1
    assert result["backup"] is not None
    assert str(result["backup"]).endswith(".db")
    items = client.get("/api/resources").json()["items"]
    assert [item["title"] for item in items] == ["保留"]
    assert client.get(f"/api/resources/{removed['id']}").status_code == 404


def test_incremental_blank_fields_clear_existing(client: TestClient) -> None:
    """D-09：更新行整行覆盖，留空的列会把库里的值清成 null。"""
    created = _create(client, "旧标题")
    patched = client.patch(
        f"/api/resources/{created['id']}", json={"alias": "旧别名", "remark": "旧备注"}
    )
    assert patched.status_code == 200, patched.text

    content = _sheet(
        ["编号", "标题*", "类型", "别名", "备注"],
        [[created["code"], "新标题", "漫画", None, None]],
    )
    result = _upload(client, "resource", content)
    assert result["updated"] == 1

    detail = client.get(f"/api/resources/{created['id']}").json()
    assert detail["title"] == "新标题"
    assert detail["alias"] is None
    assert detail["remark"] is None
    assert detail["type_id"] == COMIC


def test_invalid_kind_and_content(client: TestClient) -> None:
    bad_kind = client.get("/api/impexp/export", params={"kind": "nope"})
    assert bad_kind.status_code == 400
    bad_content = client.post(
        "/api/impexp/preflight", json={"kind": "resource", "content": "not-base64!!"}
    )
    assert bad_content.status_code == 400
    assert bad_content.json()["code"] == "import_invalid"
