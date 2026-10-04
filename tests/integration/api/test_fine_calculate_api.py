"""手动结算罚款（UC-015 / FR-015）集成测试。

依据：specs/14-api-spec.md §2.6（POST /fines/calculate）；specs/03-use-cases.md UC-015。
复用 tests/integration/api/conftest.py 的 client/session fixture。
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from src.domain.common.enums import LoanStatus, Role
from src.domain.model import Loan
from src.infrastructure.clock import FixedClock
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.fine_rule import FineRuleORM
from src.infrastructure.repositories.library_item_repository import (
    LibraryItemRepositoryImpl,
)
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl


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


def _make_returned_overdue_loan(
    session, barcode: str, reader_id: int, due_date: date, returned_at: date
) -> int:
    """直接落一条 RETURNED 且已超期的 Loan（不触发 return 自动生成罚款）。"""
    clock = FixedClock(date(2026, 10, 1))
    item_repo = LibraryItemRepositoryImpl(session, clock)
    item = item_repo.get_by_barcode(barcode)
    loan_repo = LoanRepositoryImpl(session, clock)
    loan = Loan(
        id=None,
        reader_id=reader_id,
        item_id=item.id,
        borrowed_at=due_date - timedelta(days=30),
        due_date=due_date,
        returned_at=returned_at,
        operator_id=1,
        operator_role=Role.LIBRARIAN,
        status=LoanStatus.RETURNED,
    )
    saved = loan_repo.save(loan)
    session.commit()
    return saved.id


def _make_overdue_loan(session, barcode: str, reader_id: int, due_date: date) -> int:
    """直接落一条 ACTIVE 超期 Loan（未归还，用于 LOAN_NOT_RETURNED 校验）。"""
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
    saved = loan_repo.save(loan)
    item.mark_borrowed()
    item_repo.save(item)
    session.commit()
    return saved.id


def test_calculate_returns_fine(client: TestClient, session):
    rid = _create_reader(client, "C-R1")
    _create_item(client, "CBC1")
    loan_id = _make_returned_overdue_loan(
        session, "CBC1", rid, date(2026, 9, 20), date(2026, 10, 1)
    )
    r = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": loan_id},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["loan_id"] == loan_id
    assert data["fine_id"] > 0
    assert data["overdue_days"] == 11
    assert data["amount"] == 2.20  # 11 天 × 0.20 元/天（种子 CHINESE_BOOK）
    assert data["status"] == "UNPAID"


def test_calculate_idempotent(client: TestClient, session):
    rid = _create_reader(client, "C-R2")
    _create_item(client, "CBC2")
    loan_id = _make_returned_overdue_loan(
        session, "CBC2", rid, date(2026, 9, 20), date(2026, 10, 1)
    )
    first = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": loan_id},
        headers={"X-Librarian-Id": "1"},
    )
    assert first.status_code == 200
    first_id = first.json()["fine_id"]
    second = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": loan_id},
        headers={"X-Librarian-Id": "1"},
    )
    assert second.status_code == 200
    assert second.json()["fine_id"] == first_id  # 幂等，不重复生成


def test_calculate_not_returned(client: TestClient, session):
    rid = _create_reader(client, "C-R3")
    _create_item(client, "CBC3")
    loan_id = _make_overdue_loan(session, "CBC3", rid, date(2026, 9, 20))
    r = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": loan_id},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "LOAN_NOT_RETURNED"


def test_calculate_loan_not_found(client: TestClient):
    r = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": 999999},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"


def test_calculate_forbidden_for_reader(client: TestClient):
    rid = _create_reader(client, "C-R4")
    r = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": 1},
        headers={"X-User-Id": str(rid)},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"


def test_calculate_rule_not_configured_rolls_back(client: TestClient, session):
    """TC-015 规则缺失场景：未配置 FineRule → 500 RULE_NOT_CONFIGURED，
    且事务回滚、不产生任何罚款记录（BR-017 / 配置缺失回滚）。"""
    rid = _create_reader(client, "C-R5")
    _create_item(client, "CBC5")
    loan_id = _make_returned_overdue_loan(
        session, "CBC5", rid, date(2026, 9, 20), date(2026, 10, 1)
    )
    # 删除该 item_type 的罚款规则（模拟未配置）
    deleted = session.query(FineRuleORM).filter_by(item_type="CHINESE_BOOK").delete()
    session.commit()
    assert deleted >= 1

    r = client.post(
        "/api/v1/fines/calculate",
        json={"loan_id": loan_id},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 500, r.text
    assert r.json()["code"] == "RULE_NOT_CONFIGURED"

    # 事务回滚：未产生任何罚款记录
    assert session.query(FineRecordORM).filter_by(loan_id=loan_id).count() == 0
