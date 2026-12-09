"""T18 罚款接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.6；`docs/team/D-D1-接口适配层草案.md` §3（fines）。

造数：借书 → 把 due_date 改到过去 → 还书 → 产生 UNPAID 罚款。
"""

from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import update

from src.infrastructure.orm_models.loan import LoanORM

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _overdue_fine(client: TestClient, session, barcode: str) -> tuple[int, int]:
    """返回 (reader_id, fine_id)。"""
    reader = client.post(
        f"{BASE}/readers",
        json={"name": "欠费读者", "reader_no": f"T18-{barcode}", "reader_category": "UNDERGRADUATE"},
    ).json()
    reader_id = reader["reader_id"]
    client.post(f"{BASE}/cards", json={"reader_id": reader_id}, headers=ADMIN)
    title = client.post(
        f"{BASE}/titles", json={"title": "T18 罚款书", "item_type": "CHINESE_BOOK"}, headers=LIBS
    ).json()
    client.post(
        f"{BASE}/titles/{title['title_id']}/items",
        json={"barcode": barcode, "location": "D-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    loan = client.post(
        f"{BASE}/loans", json={"reader_id": reader_id, "barcode": barcode}, headers=LIBS
    ).json()

    session.execute(
        update(LoanORM).where(LoanORM.id == loan["loan_id"]).values(due_date=date(2026, 9, 20))
    )
    session.commit()

    returned = client.post(
        f"{BASE}/loans/{loan['loan_id']}/return", json={"reader_id": reader_id}, headers=LIBS
    ).json()
    return reader_id, returned["fine_id"]


# ---------------------------------------------------------------- 查询
def test_list_fines_full_fields(client: TestClient, session):
    reader_id, fine_id = _overdue_fine(client, session, "T18-B1")

    body = client.get(f"{BASE}/fines", headers=LIBS).json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 1
    row = body["items"][0]
    assert row["fine_id"] == fine_id
    assert row["reader_id"] == reader_id
    assert row["reader_no"] == "T18-T18-B1"
    assert row["title"] == "T18 罚款书"
    assert row["status"] == "UNPAID"
    assert row["paid_at"] is None
    assert row["amount"] > 0
    assert row["overdue_days"] == 11


def test_filter_fines_by_status_and_keyword(client: TestClient, session):
    _overdue_fine(client, session, "T18-B2")

    unpaid = client.get(f"{BASE}/fines?status=UNPAID", headers=LIBS).json()
    paid = client.get(f"{BASE}/fines?status=PAID", headers=LIBS).json()
    assert unpaid["total"] == 1 and paid["total"] == 0

    by_keyword = client.get(f"{BASE}/fines?keyword=T18 罚款书", headers=LIBS).json()
    assert by_keyword["total"] == 1

    outside = client.get(
        f"{BASE}/fines?date_from=2026-10-02", headers=LIBS
    ).json()
    assert outside["total"] == 0


def test_reader_me_fines_and_forbidden_full_list(client: TestClient, session):
    reader_id, _ = _overdue_fine(client, session, "T18-B3")

    mine = client.get(f"{BASE}/fines/me", headers={"X-User-Id": str(reader_id)}).json()
    assert mine["total"] == 1

    forbidden = client.get(f"{BASE}/fines", headers={"X-User-Id": str(reader_id)})
    assert forbidden.status_code == 403


# ---------------------------------------------------------------- 汇总
def test_fine_summary_reflects_payment(client: TestClient, session):
    _, fine_id = _overdue_fine(client, session, "T18-B4")

    before = client.get(f"{BASE}/fines/summary", headers=LIBS).json()
    assert before["unpaid_count"] == 1
    assert before["unpaid_amount"] > 0
    assert before["paid_this_month_count"] == 0
    assert before["month"] == "2026-10"

    paid = client.post(f"{BASE}/fines/{fine_id}/pay", headers=LIBS)
    assert paid.status_code == 200, paid.text
    assert paid.json()["status"] == "PAID"
    assert paid.json()["paid_at"] is not None

    after = client.get(f"{BASE}/fines/summary", headers=LIBS).json()
    assert after["unpaid_count"] == 0
    assert after["paid_this_month_count"] == 1
    assert after["paid_this_month_amount"] == before["unpaid_amount"]


# ---------------------------------------------------------------- 缴纳
def test_pay_fine_and_double_pay_conflict(client: TestClient, session):
    _, fine_id = _overdue_fine(client, session, "T18-B5")

    first = client.post(f"{BASE}/fines/{fine_id}/pay", headers=LIBS)
    assert first.status_code == 200

    second = client.post(f"{BASE}/fines/{fine_id}/pay", headers=LIBS)
    assert second.status_code == 409
    assert second.json()["details"]["reason"] == "ALREADY_PAID"


def test_pay_fine_requires_manager(client: TestClient, session):
    reader_id, fine_id = _overdue_fine(client, session, "T18-B6")
    resp = client.post(f"{BASE}/fines/{fine_id}/pay", headers={"X-User-Id": str(reader_id)})
    assert resp.status_code == 403


def test_pay_unknown_fine(client: TestClient):
    resp = client.post(f"{BASE}/fines/999999/pay", headers=LIBS)
    assert resp.status_code == 404
