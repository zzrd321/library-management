"""T15 图书/副本 CRUD 集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.3；`docs/team/D-D1-接口适配层草案.md` §3（catalog）。

覆盖：标题详情/编辑（item_type 不可改）/删除（有副本 409）、副本列表与筛选、
      按条码查副本、剔旧（在借 409）、角色守卫。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _create_title(client: TestClient, title: str = "T15 图书") -> int:
    resp = client.post(
        f"{BASE}/titles",
        json={
            "title": title,
            "authors": "作者甲",
            "isbn": "9787000000001",
            "publisher": "测试出版社",
            "category_code": "TP",
            "item_type": "CHINESE_BOOK",
        },
        headers=LIBS,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["title_id"]


def _add_item(client: TestClient, title_id: int, barcode: str) -> dict:
    resp = client.post(
        f"{BASE}/titles/{title_id}/items",
        json={"barcode": barcode, "location": "A-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _borrow(client: TestClient, barcode: str) -> None:
    reader = client.post(
        f"{BASE}/readers",
        json={"name": "借书人", "reader_no": f"T15-R-{barcode}", "reader_category": "UNDERGRADUATE"},
    ).json()
    client.post(f"{BASE}/cards", json={"reader_id": reader["reader_id"]}, headers=ADMIN)
    loan = client.post(
        f"{BASE}/loans", json={"reader_id": reader["reader_id"], "barcode": barcode}, headers=LIBS
    )
    assert loan.status_code == 201, loan.text


# ---------------------------------------------------------------- 列表与详情
def test_title_list_has_item_and_available_counts(client: TestClient):
    title_id = _create_title(client, "T15 计数书")
    _add_item(client, title_id, "T15-C1")
    _add_item(client, title_id, "T15-C2")

    body = client.get(f"{BASE}/titles?keyword=T15 计数书", headers=LIBS).json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["item_count"] == 2
    assert item["available_count"] == 2

    _borrow(client, "T15-C1")
    after = client.get(f"{BASE}/titles?keyword=T15 计数书", headers=LIBS).json()["items"][0]
    assert after["item_count"] == 2
    assert after["available_count"] == 1


def test_title_detail_and_not_found(client: TestClient):
    title_id = _create_title(client)
    body = client.get(f"{BASE}/titles/{title_id}", headers=LIBS).json()
    assert body["title_id"] == title_id
    assert body["item_count"] == 0
    assert body["item_type"] == "CHINESE_BOOK"

    missing = client.get(f"{BASE}/titles/999999", headers=LIBS)
    assert missing.status_code == 404


# ---------------------------------------------------------------- 编辑
def test_update_title_bibliographic(client: TestClient):
    title_id = _create_title(client, "旧书名")
    resp = client.put(
        f"{BASE}/titles/{title_id}",
        json={"title": "新书名", "publisher": "新出版社", "category_code": "I247"},
        headers=LIBS,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["title"] == "新书名"
    assert body["publisher"] == "新出版社"
    assert body["category_code"] == "I247"


def test_update_title_ignores_item_type(client: TestClient):
    title_id = _create_title(client, "类型不可改")
    resp = client.put(
        f"{BASE}/titles/{title_id}",
        json={"title": "类型不可改-2", "item_type": "FOREIGN_BOOK"},
        headers=LIBS,
    )
    assert resp.status_code == 200
    assert resp.json()["item_type"] == "CHINESE_BOOK"


def test_update_title_rejects_empty_title(client: TestClient):
    title_id = _create_title(client)
    resp = client.put(f"{BASE}/titles/{title_id}", json={"title": "   "}, headers=LIBS)
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


# ---------------------------------------------------------------- 删除
def test_delete_title_blocked_when_items_exist(client: TestClient):
    title_id = _create_title(client)
    _add_item(client, title_id, "T15-D1")

    resp = client.delete(f"{BASE}/titles/{title_id}", headers=LIBS)
    assert resp.status_code == 409
    body = resp.json()
    assert body["code"] == "FK_CONSTRAINT"
    assert body["details"]["reason"] == "FK_CONSTRAINT"


def test_delete_title_after_items_removed(client: TestClient):
    title_id = _create_title(client)
    item = _add_item(client, title_id, "T15-D2")
    assert client.delete(f"{BASE}/items/{item['item_id']}", headers=LIBS).status_code == 204

    resp = client.delete(f"{BASE}/titles/{title_id}", headers=LIBS)
    assert resp.status_code == 204
    assert client.get(f"{BASE}/titles/{title_id}", headers=LIBS).status_code == 404


# ---------------------------------------------------------------- 副本
def test_list_items_with_fields_and_filter(client: TestClient):
    title_id = _create_title(client)
    item = _add_item(client, title_id, "T15-I1")

    body = client.get(f"{BASE}/titles/{title_id}/items", headers=LIBS).json()
    assert set(body) == {"items", "total", "page", "size"}
    row = body["items"][0]
    assert row["item_id"] == item["item_id"]
    assert row["title"] == "T15 图书"
    assert row["barcode"] == "T15-I1"
    assert row["status"] == "AVAILABLE"
    assert row["location"] == "A-01"

    empty = client.get(
        f"{BASE}/titles/{title_id}/items?status=UNAVAILABLE", headers=LIBS
    ).json()
    assert empty["total"] == 0


def test_list_items_unknown_title(client: TestClient):
    resp = client.get(f"{BASE}/titles/999999/items", headers=LIBS)
    assert resp.status_code == 404


def test_get_item_by_barcode(client: TestClient):
    title_id = _create_title(client)
    _add_item(client, title_id, "T15-B1")

    body = client.get(f"{BASE}/items/by-barcode/T15-B1", headers=LIBS).json()
    assert body["barcode"] == "T15-B1"
    assert body["title"] == "T15 图书"
    assert body["status"] == "AVAILABLE"

    missing = client.get(f"{BASE}/items/by-barcode/NOPE", headers=LIBS)
    assert missing.status_code == 404


def test_delete_borrowed_item_blocked(client: TestClient):
    title_id = _create_title(client)
    item = _add_item(client, title_id, "T15-B2")
    _borrow(client, "T15-B2")

    resp = client.delete(f"{BASE}/items/{item['item_id']}", headers=LIBS)
    assert resp.status_code == 409
    assert resp.json()["details"]["reason"] == "ITEM_NOT_AVAILABLE"


# ---------------------------------------------------------------- 角色
def test_reader_cannot_delete_or_list_items(client: TestClient):
    title_id = _create_title(client)
    item = _add_item(client, title_id, "T15-R1")
    headers = {"X-User-Id": "1"}

    assert client.get(f"{BASE}/titles/{title_id}", headers=headers).status_code == 200
    assert client.get(f"{BASE}/titles/{title_id}/items", headers=headers).status_code == 403
    assert client.delete(f"{BASE}/titles/{title_id}", headers=headers).status_code == 403
    assert client.delete(f"{BASE}/items/{item['item_id']}", headers=headers).status_code == 403
    assert client.put(
        f"{BASE}/titles/{title_id}", json={"title": "x"}, headers=headers
    ).status_code == 403
