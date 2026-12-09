"""T13 读者 CRUD 集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.1；`docs/team/D-D1-接口适配层草案.md` §3（readers）。
覆盖：列表分页/筛选、详情、编辑（含口令不被清空）、逻辑删除（含在途业务拦截）、
      按证号查读者（工作台）、角色守卫。
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.security import hash_password

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _register(
    client: TestClient,
    reader_no: str,
    *,
    name: str = "张三",
    category: str = "UNDERGRADUATE",
    grade: str | None = "2024级",
):
    return client.post(
        f"{BASE}/readers",
        json={
            "name": name,
            "reader_no": reader_no,
            "reader_category": category,
            "contact": "13800000000",
            "grade": grade,
        },
    )


def _issue_card(client: TestClient, reader_id: int) -> str:
    resp = client.post(f"{BASE}/cards", json={"reader_id": reader_id}, headers=ADMIN)
    assert resp.status_code == 201, resp.text
    return resp.json()["card_no"]


def _borrow_one(client: TestClient, reader_id: int, barcode: str = "T13-B1") -> None:
    title = client.post(
        f"{BASE}/titles",
        json={"title": "T13 测试书", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    ).json()
    item = client.post(
        f"{BASE}/titles/{title['title_id']}/items",
        json={"barcode": barcode, "location": "A-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    assert item.status_code == 201, item.text
    loan = client.post(
        f"{BASE}/loans", json={"reader_id": reader_id, "barcode": barcode}, headers=LIBS
    )
    assert loan.status_code == 201, loan.text


# ---------------------------------------------------------------- 列表
def test_list_readers_returns_page_shape_and_fields(client: TestClient):
    for i in range(3):
        assert _register(client, f"T13-{i}").status_code == 201

    resp = client.get(f"{BASE}/readers?page=1&size=2", headers=LIBS)
    body = resp.json()
    assert resp.status_code == 200, body
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 3
    assert len(body["items"]) == 2

    item = body["items"][0]
    for field in (
        "reader_id",
        "reader_no",
        "name",
        "reader_category",
        "grade",
        "card_no",
        "card_status",
        "active_count",
        "max_books",
        "overdue_count",
        "unpaid_amount",
        "active_reservations",
    ):
        assert field in item, field


def test_list_readers_keyword_and_category_filter(client: TestClient):
    _register(client, "T13-K1", name="李四")
    _register(client, "T13-K2", name="王五", category="TEACHER", grade=None)

    by_name = client.get(f"{BASE}/readers?keyword=李四", headers=LIBS).json()
    assert by_name["total"] == 1 and by_name["items"][0]["name"] == "李四"

    by_category = client.get(f"{BASE}/readers?reader_category=TEACHER", headers=LIBS).json()
    assert by_category["total"] == 1
    assert by_category["items"][0]["reader_category"] == "TEACHER"


def test_list_readers_card_status_none(client: TestClient):
    created = _register(client, "T13-C1").json()
    client.get(f"{BASE}/readers?card_status=NONE", headers=LIBS)  # 触发筛选分支

    no_card = client.get(f"{BASE}/readers?card_status=NONE&keyword=T13-C1", headers=LIBS).json()
    assert no_card["total"] == 1

    _issue_card(client, created["reader_id"])
    active = client.get(
        f"{BASE}/readers?card_status=ACTIVE&keyword=T13-C1", headers=LIBS
    ).json()
    assert active["total"] == 1
    assert active["items"][0]["card_status"] == "ACTIVE"


def test_list_readers_requires_manager_role(client: TestClient):
    resp = client.get(f"{BASE}/readers", headers={"X-User-Id": "1"})
    assert resp.status_code == 403
    assert resp.json()["code"] == "PERMISSION_DENIED"


# ---------------------------------------------------------------- 详情
def test_reader_detail_with_card_and_loans(client: TestClient):
    created = _register(client, "T13-D1").json()
    reader_id = created["reader_id"]
    card_no = _issue_card(client, reader_id)
    _borrow_one(client, reader_id)

    body = client.get(f"{BASE}/readers/{reader_id}", headers=LIBS).json()
    assert body["reader_no"] == "T13-D1"
    assert body["card"]["card_no"] == card_no
    assert body["active_count"] == 1
    assert body["loan_days"] > 0
    assert len(body["active_loans"]) == 1
    assert body["active_loans"][0]["item_barcode"] == "T13-B1"


def test_reader_detail_not_found(client: TestClient):
    resp = client.get(f"{BASE}/readers/999999", headers=LIBS)
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


# ---------------------------------------------------------------- 编辑
def test_update_reader_profile(client: TestClient):
    created = _register(client, "T13-U1").json()
    resp = client.put(
        f"{BASE}/readers/{created['reader_id']}",
        json={"name": "改名后", "contact": "13900009999", "grade": "2025级"},
        headers=LIBS,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["name"] == "改名后"
    assert body["contact"] == "13900009999"
    assert body["grade"] == "2025级"

    again = client.get(f"{BASE}/readers/{created['reader_id']}", headers=LIBS).json()
    assert again["name"] == "改名后"


def test_update_reader_keeps_password(client: TestClient, session):
    """编辑资料不得清空 password_hash（T11 登录仍可用）。"""
    session.add(
        ReaderORM(
            reader_no="T13-PWD",
            name="有口令的读者",
            reader_category="UNDERGRADUATE",
            registered_at=date(2026, 9, 1),
            password_hash=hash_password("pw123456"),
        )
    )
    session.commit()

    listing = client.get(f"{BASE}/readers?keyword=T13-PWD", headers=LIBS).json()
    reader_id = listing["items"][0]["reader_id"]

    updated = client.put(
        f"{BASE}/readers/{reader_id}", json={"name": "改名后仍有口令"}, headers=LIBS
    )
    assert updated.status_code == 200

    login = client.post(
        f"{BASE}/auth/login", json={"account": "T13-PWD", "password": "pw123456"}
    )
    assert login.status_code == 200, login.text
    assert login.json()["role"] == "READER"


def test_update_reader_rejects_empty_name(client: TestClient):
    created = _register(client, "T13-U2").json()
    resp = client.put(f"{BASE}/readers/{created['reader_id']}", json={"name": "   "}, headers=LIBS)
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


# ---------------------------------------------------------------- 删除
def test_delete_reader_logical(client: TestClient):
    created = _register(client, "T13-X1").json()
    reader_id = created["reader_id"]

    resp = client.delete(f"{BASE}/readers/{reader_id}", headers=ADMIN)
    assert resp.status_code == 204

    assert client.get(f"{BASE}/readers/{reader_id}", headers=LIBS).status_code == 404
    listing = client.get(f"{BASE}/readers?keyword=T13-X1", headers=LIBS).json()
    assert listing["total"] == 0


def test_delete_reader_blocked_by_active_loan(client: TestClient):
    created = _register(client, "T13-X2").json()
    reader_id = created["reader_id"]
    _issue_card(client, reader_id)
    _borrow_one(client, reader_id, barcode="T13-B2")

    resp = client.delete(f"{BASE}/readers/{reader_id}", headers=ADMIN)
    assert resp.status_code == 409
    body = resp.json()
    assert body["code"] == "BUSINESS_RULE_VIOLATION"
    assert body["details"]["reason"] == "INFLIGHT_BUSINESS"


def test_delete_reader_requires_admin(client: TestClient):
    created = _register(client, "T13-X3").json()
    resp = client.delete(f"{BASE}/readers/{created['reader_id']}", headers=LIBS)
    assert resp.status_code == 403


# ---------------------------------------------------------------- 工作台
def test_workbench_lookup_by_card(client: TestClient):
    created = _register(client, "T13-W1").json()
    reader_id = created["reader_id"]
    card_no = _issue_card(client, reader_id)
    _borrow_one(client, reader_id, barcode="T13-B3")

    resp = client.get(f"{BASE}/readers/by-card/{card_no}", headers=LIBS)
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["reader_no"] == "T13-W1"
    assert body["card_no"] == card_no
    assert body["card_status"] == "ACTIVE"
    assert body["active_count"] == 1
    assert body["has_overdue"] is False
    assert body["max_books"] == 5  # UNDERGRADUATE 规则
    assert body["loan_days"] == 30


def test_workbench_unknown_card_returns_404(client: TestClient):
    resp = client.get(f"{BASE}/readers/by-card/NO-SUCH-CARD", headers=LIBS)
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"
