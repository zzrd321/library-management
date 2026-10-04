"""查询借阅信息 + 未缴罚款查询 集成测试（UC-013 / FR-013 / FR-015 查询部分）。

依据：specs/15-test-plan.md TC-011（查询借阅成功）、TC-015（罚款查询）；specs/14-api-spec.md §2.6、§2.7。
复用 tests/integration/api/conftest.py 的 client/session fixture（内存库 + 同一 Session 注入），
与 test_circulation_api.py 的读写跨可见性保持一致。
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from src.domain.common.enums import Role
from src.domain.model import Loan
from src.infrastructure import orm_models  # noqa: F401  注册全部表
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories.library_item_repository import (
    LibraryItemRepositoryImpl,
)
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl


# ---------- 辅助：准备读者/标题/副本/借出 ----------

def _create_reader(client: TestClient, reader_no: str) -> int:
    r = client.post(
        "/api/v1/readers",
        json={"name": "读者", "reader_category": "UNDERGRADUATE", "reader_no": reader_no},
    )
    assert r.status_code == 201, r.text
    rid = r.json()["reader_id"]
    c = client.post("/api/v1/cards", json={"reader_id": rid}, headers={"X-Admin-Id": "1"})
    assert c.status_code == 201
    return rid


def _create_item(client: TestClient, barcode: str, item_type: str = "CHINESE_BOOK") -> int:
    t = client.post(
        "/api/v1/titles",
        json={
            "title": "算法导论",
            "authors": "Cormen",
            "isbn": "9780262033848",
            "publisher": "MIT",
            "category_code": "TP",
            "item_type": item_type,
        },
        headers={"X-Librarian-Id": "1"},
    )
    assert t.status_code == 201, t.text
    tid = t.json()["title_id"]
    i = client.post(
        f"/api/v1/titles/{tid}/items",
        json={"barcode": barcode, "location": "A-1", "item_type": item_type},
        headers={"X-Librarian-Id": "1"},
    )
    assert i.status_code == 201, i.text
    return tid


def _borrow(client: TestClient, reader_id: int, barcode: str) -> TestClient:
    return client.post(
        "/api/v1/loans",
        json={"reader_id": reader_id, "barcode": barcode},
        headers={"X-Librarian-Id": "1"},
    )


def _make_overdue_loan(session, barcode: str, reader_id: int, due_date: date) -> int:
    """直接落一条 ACTIVE Loan（due_date < today），并同步将副本置 BORROWED。"""
    clock = FixedClock(date(2026, 10, 1))
    item_repo = LibraryItemRepositoryImpl(session, clock)
    item = item_repo.get_by_barcode(barcode)
    loan_repo = LoanRepositoryImpl(session, clock)
    loan = Loan(
        id=None,
        reader_id=reader_id,
        item_id=item.id,
        borrowed_at=date(2026, 9, 1),
        due_date=due_date,
        returned_at=None,
        operator_id=1,
        operator_role=Role.LIBRARIAN,
    )
    saved_loan = loan_repo.save(loan)
    item.mark_borrowed()
    item_repo.save(item)
    session.commit()
    return saved_loan.id


# ---------- 查询借阅信息（UC-013 / FR-013） ----------

def test_query_my_loans_success(client: TestClient):
    rid = _create_reader(client, "Q-R1")
    _create_item(client, "QBC1")
    _borrow(client, rid, "QBC1")
    r = client.get("/api/v1/loans/readers/me/loans", headers={"X-User-Id": str(rid)})
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert len(items) == 1
    loan = items[0]
    assert loan["item_barcode"] == "QBC1"
    assert loan["is_overdue"] is False
    assert loan["fine_amount"] == 0.0
    assert loan["fine_status"] is None
    assert loan["returned_at"] is None


def test_reader_query_other_forbidden(client: TestClient):
    rid_a = _create_reader(client, "Q-RA")
    _create_item(client, "QBC-A")
    _borrow(client, rid_a, "QBC-A")
    rid_b = _create_reader(client, "Q-RB")
    r = client.get(
        f"/api/v1/loans?reader_id={rid_b}",
        headers={"X-User-Id": str(rid_a)},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"


def test_librarian_query_reader(client: TestClient):
    rid = _create_reader(client, "Q-RL")
    _create_item(client, "QBC-L")
    _borrow(client, rid, "QBC-L")
    r = client.get(
        f"/api/v1/loans?reader_id={rid}",
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert len(items) == 1
    assert items[0]["item_barcode"] == "QBC-L"


def test_query_empty_list(client: TestClient):
    rid = _create_reader(client, "Q-EMPTY")
    r = client.get("/api/v1/loans/readers/me/loans", headers={"X-User-Id": str(rid)})
    assert r.status_code == 200
    assert r.json()["items"] == []


def test_query_overdue_flag(client: TestClient, session):
    rid = _create_reader(client, "Q-OVD")
    _create_item(client, "QBC-O")
    _make_overdue_loan(session, "QBC-O", rid, date(2026, 9, 20))
    r = client.get("/api/v1/loans/readers/me/loans", headers={"X-User-Id": str(rid)})
    assert r.status_code == 200, r.text
    items = [x for x in r.json()["items"] if x["item_barcode"] == "QBC-O"]
    assert len(items) == 1
    assert items[0]["is_overdue"] is True


def test_query_loan_with_fine(client: TestClient, session):
    rid = _create_reader(client, "Q-FINE")
    _create_item(client, "QBC-F")
    loan_id = _make_overdue_loan(session, "QBC-F", rid, date(2026, 9, 20))
    ret = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert ret.status_code == 200
    r = client.get("/api/v1/loans/readers/me/loans", headers={"X-User-Id": str(rid)})
    assert r.status_code == 200, r.text
    items = [x for x in r.json()["items"] if x["item_barcode"] == "QBC-F"]
    assert len(items) == 1
    loan = items[0]
    assert loan["returned_at"] is not None  # 已归还历史也返回（find_by_reader 全状态）
    assert loan["fine_amount"] > 0
    assert loan["fine_status"] == "UNPAID"


# ---------- 未缴罚款查询（FR-015 查询部分） ----------

def test_librarian_query_unpaid_fines(client: TestClient, session):
    rid = _create_reader(client, "Q-FQ")
    _create_item(client, "QBC-Q")
    loan_id = _make_overdue_loan(session, "QBC-Q", rid, date(2026, 9, 20))
    ret = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert ret.status_code == 200
    r = client.get(
        f"/api/v1/fines?reader_id={rid}",
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert len(items) >= 1
    fine = items[0]
    assert fine["amount"] > 0
    assert fine["status"] == "UNPAID"
    assert fine["loan_id"] == loan_id


def test_reader_query_fines_forbidden(client: TestClient):
    rid = _create_reader(client, "Q-FRB")
    r = client.get(
        f"/api/v1/fines?reader_id={rid}",
        headers={"X-User-Id": str(rid)},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"


def test_query_reader_not_found(client: TestClient):
    r = client.get(
        "/api/v1/loans?reader_id=999999",
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"
