"""预约 API 集成测试（UC-014，覆盖 TC-012~013 与 H.1~H.9）。

依据：T-10 计划。复用 T-06 conftest 的 client/session fixture（:memory: + StaticPool，
client 与 test 共享同一 session 对象，故可直接经 session 调整借阅证状态）。
"""

from __future__ import annotations

import pytest

from src.infrastructure.orm_models.borrow_card import BorrowCardORM

BASE = "/api/v1"


def _register_reader(client, reader_no: str, category: str = "UNDERGRADUATE") -> int:
    resp = client.post(
        f"{BASE}/readers",
        json={"name": reader_no, "reader_category": category, "reader_no": reader_no, "contact": "c"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["reader_id"]


def _issue_card(client, reader_id: int) -> str:
    resp = client.post(f"{BASE}/cards", json={"reader_id": reader_id}, headers={"X-Admin-Id": "1"})
    assert resp.status_code == 201, resp.text
    return resp.json()["card_no"]


def _create_title(client, item_type: str = "CHINESE_BOOK") -> int:
    resp = client.post(f"{BASE}/titles", json={"title": "Book", "item_type": item_type}, headers={"X-Librarian-Id": "1"})
    assert resp.status_code == 201, resp.text
    return resp.json()["title_id"]


def _add_item(client, title_id: int, barcode: str, item_type: str = "CHINESE_BOOK") -> int:
    resp = client.post(
        f"{BASE}/titles/{title_id}/items",
        json={"barcode": barcode, "location": "L", "item_type": item_type},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["item_id"]


def _borrow(client, reader_id: int, barcode: str) -> None:
    resp = client.post(
        f"{BASE}/loans",
        json={"reader_id": reader_id, "barcode": barcode},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 201, resp.text


def _freeze_card(session, reader_id: int) -> None:
    card = session.query(BorrowCardORM).filter_by(reader_id=reader_id).first()
    assert card is not None
    card.status = "FROZEN"
    session.commit()


# ---- 用例 ----

def test_reserve_success_by_reader(client):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)
    title_id = _create_title(client)
    barcode = "BC1"
    _add_item(client, title_id, barcode)
    _borrow(client, reader_id, barcode)  # 让标题下无 AVAILABLE 副本

    resp = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": str(reader_id)})
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "WAITING"
    assert body["queue_position"] == 1
    assert isinstance(body["reservation_id"], int)


def test_reserve_rejected_when_available_exists(client):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)
    title_id = _create_title(client)
    _add_item(client, title_id, "BC1")  # 未借出，存在 AVAILABLE

    resp = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": str(reader_id)})
    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "RESERVATION_NOT_ALLOWED"
    assert resp.json()["details"]["reason"] == "AVAILABLE_EXISTS"


def test_reserve_rejected_when_limit_reached(client):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)
    # 3 个不同标题各借出一件，预留 3 个有效预约位
    barcodes = {}
    for i in range(3):
        tid = _create_title(client)
        bc = f"BC{i}"
        _add_item(client, tid, bc)
        _borrow(client, reader_id, bc)
        barcodes[i] = (tid, bc)
    for i in range(3):
        r = client.post(f"{BASE}/reservations", json={"title_id": barcodes[i][0]}, headers={"X-User-Id": str(reader_id)})
        assert r.status_code == 201, r.text
    # 第 4 个标题（不同标题，避免 DUPLICATE）
    tid4 = _create_title(client)
    _add_item(client, tid4, "BC4")
    _borrow(client, reader_id, "BC4")
    r4 = client.post(f"{BASE}/reservations", json={"title_id": tid4}, headers={"X-User-Id": str(reader_id)})
    assert r4.status_code == 409, r4.text
    assert r4.json()["details"]["reason"] == "LIMIT_REACHED"


def test_reserve_rejected_when_duplicate(client):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)
    title_id = _create_title(client)
    barcode = "BC1"
    _add_item(client, title_id, barcode)
    _borrow(client, reader_id, barcode)

    r1 = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": str(reader_id)})
    assert r1.status_code == 201, r1.text
    r2 = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": str(reader_id)})
    assert r2.status_code == 409, r2.text
    assert r2.json()["details"]["reason"] == "DUPLICATE"


def test_reserve_rejected_when_card_inactive(client, session):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)
    title_id = _create_title(client)
    barcode = "BC1"
    _add_item(client, title_id, barcode)
    _borrow(client, reader_id, barcode)  # 标题无 AVAILABLE
    _freeze_card(session, reader_id)  # 借阅证置 FROZEN

    resp = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": str(reader_id)})
    assert resp.status_code == 409, resp.text
    assert resp.json()["code"] == "CARD_NOT_ACTIVE"


def test_reserve_rejected_when_reader_not_found(client):
    # 读者加载在标题可用性校验之前：读者不存在即返回 404，无需先构造不可用副本
    title_id = _create_title(client)
    resp = client.post(f"{BASE}/reservations", json={"title_id": title_id}, headers={"X-User-Id": "99999"})
    assert resp.status_code == 404, resp.text
    assert resp.json()["code"] == "NOT_FOUND"


def test_reserve_rejected_when_title_not_found(client):
    reader_id = _register_reader(client, "R1")
    _issue_card(client, reader_id)

    resp = client.post(f"{BASE}/reservations", json={"title_id": 99999}, headers={"X-User-Id": str(reader_id)})
    assert resp.status_code == 404, resp.text
    assert resp.json()["code"] == "NOT_FOUND"


def test_reserve_rejected_when_reader_impersonates(client):
    reader_a = _register_reader(client, "RA")
    _issue_card(client, reader_a)
    reader_b = _register_reader(client, "RB")
    _issue_card(client, reader_b)
    title_id = _create_title(client)
    barcode = "BC1"
    _add_item(client, title_id, barcode)
    _borrow(client, reader_a, barcode)  # 标题无 AVAILABLE（以 A 借出）

    resp = client.post(
        f"{BASE}/reservations",
        json={"title_id": title_id, "reader_id": reader_b},
        headers={"X-User-Id": str(reader_a)},
    )
    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "PERMISSION_DENIED"


def test_reserve_success_by_librarian_for_reader(client):
    reader_b = _register_reader(client, "RB")
    _issue_card(client, reader_b)
    title_id = _create_title(client)
    barcode = "BC1"
    _add_item(client, title_id, barcode)
    _borrow(client, reader_b, barcode)  # 标题无 AVAILABLE

    resp = client.post(
        f"{BASE}/reservations",
        json={"title_id": title_id, "reader_id": reader_b},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "WAITING"
    assert body["queue_position"] == 1
