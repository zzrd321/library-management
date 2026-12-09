"""T16 借阅查询与工作台接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.4；`docs/team/D-D1-接口适配层草案.md` §3（loans）。

覆盖：按证号借书、全量借阅查询（不传 reader_id）、多条件筛选、单条详情、
      读者归属校验、`/readers/me/loans` 分页、入参二选一校验。
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update

from src.infrastructure.orm_models.loan import LoanORM

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _reader_with_card(client: TestClient, reader_no: str) -> tuple[int, str]:
    reader = client.post(
        f"{BASE}/readers",
        json={"name": f"读者{reader_no}", "reader_no": reader_no, "reader_category": "UNDERGRADUATE"},
    ).json()
    card = client.post(f"{BASE}/cards", json={"reader_id": reader["reader_id"]}, headers=ADMIN)
    assert card.status_code == 201, card.text
    return reader["reader_id"], card.json()["card_no"]


def _title_with_item(client: TestClient, barcode: str, title: str = "T16 图书") -> int:
    t = client.post(
        f"{BASE}/titles", json={"title": title, "item_type": "CHINESE_BOOK"}, headers=LIBS
    ).json()
    item = client.post(
        f"{BASE}/titles/{t['title_id']}/items",
        json={"barcode": barcode, "location": "B-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    assert item.status_code == 201, item.text
    return t["title_id"]


def _borrow(client: TestClient, payload: dict):
    return client.post(f"{BASE}/loans", json=payload, headers=LIBS)


# ---------------------------------------------------------------- 借书入参
def test_borrow_by_card_no(client: TestClient):
    reader_id, card_no = _reader_with_card(client, "T16-1")
    _title_with_item(client, "T16-B1")

    resp = _borrow(client, {"card_no": card_no, "barcode": "T16-B1"})
    body = resp.json()
    assert resp.status_code == 201, body
    assert body["loan_id"] > 0
    assert body["title"] == "T16 图书"
    assert body["item_barcode"] == "T16-B1"
    assert body["borrowed_at"] == "2026-10-01"  # FixedClock
    assert body["due_date"] == "2026-10-31"


def test_borrow_requires_exactly_one_identity(client: TestClient):
    reader_id, card_no = _reader_with_card(client, "T16-2")
    _title_with_item(client, "T16-B2")

    neither = _borrow(client, {"barcode": "T16-B2"})
    assert neither.status_code == 400
    assert neither.json()["code"] == "VALIDATION_FAILED"

    both = _borrow(client, {"reader_id": reader_id, "card_no": card_no, "barcode": "T16-B2"})
    assert both.status_code == 400


def test_borrow_unknown_card(client: TestClient):
    _title_with_item(client, "T16-B3")
    resp = _borrow(client, {"card_no": "NO-SUCH-CARD", "barcode": "T16-B3"})
    assert resp.status_code == 404


# ---------------------------------------------------------------- 全量查询
def test_list_all_loans_without_reader_id(client: TestClient):
    r1, _ = _reader_with_card(client, "T16-L1")
    _title_with_item(client, "T16-B4")
    _borrow(client, {"reader_id": r1, "barcode": "T16-B4"})

    body = client.get(f"{BASE}/loans", headers=LIBS).json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 1
    row = body["items"][0]
    for field in (
        "loan_id",
        "reader_id",
        "reader_no",
        "reader_name",
        "item_barcode",
        "title",
        "item_type",
        "borrowed_at",
        "due_date",
        "returned_at",
        "status",
        "is_overdue",
        "overdue_days",
        "fine_id",
        "fine_amount",
        "fine_status",
        "operator_id",
    ):
        assert field in row, field
    assert row["status"] == "ACTIVE"
    assert row["is_overdue"] is False


def test_filter_loans_by_status_and_keyword_and_barcode(client: TestClient):
    r1, _ = _reader_with_card(client, "T16-F1")
    _title_with_item(client, "T16-B5", title="可检索书名")
    loan = _borrow(client, {"reader_id": r1, "barcode": "T16-B5"}).json()

    by_keyword = client.get(f"{BASE}/loans?keyword=可检索书名", headers=LIBS).json()
    assert by_keyword["total"] == 1

    by_barcode = client.get(f"{BASE}/loans?barcode=T16-B5", headers=LIBS).json()
    assert by_barcode["total"] == 1

    client.post(
        f"{BASE}/loans/{loan['loan_id']}/return", json={"reader_id": r1}, headers=LIBS
    )
    active = client.get(f"{BASE}/loans?status=ACTIVE", headers=LIBS).json()
    returned = client.get(f"{BASE}/loans?status=RETURNED", headers=LIBS).json()
    assert active["total"] == 0
    assert returned["total"] == 1
    assert returned["items"][0]["returned_at"] is not None


def test_filter_overdue_only(client: TestClient, session):
    r1, _ = _reader_with_card(client, "T16-O1")
    _title_with_item(client, "T16-B6")
    loan = _borrow(client, {"reader_id": r1, "barcode": "T16-B6"}).json()

    # 把应还日期改到过去，模拟逾期
    session.execute(
        update(LoanORM)
        .where(LoanORM.id == loan["loan_id"])
        .values(due_date=date(2026, 9, 20))
    )
    session.commit()

    overdue = client.get(f"{BASE}/loans?overdue_only=true", headers=LIBS).json()
    assert overdue["total"] == 1
    row = overdue["items"][0]
    assert row["is_overdue"] is True
    assert row["overdue_days"] == 11  # 2026-09-20 → 2026-10-01

    normal = client.get(f"{BASE}/loans?overdue_only=false", headers=LIBS).json()
    assert normal["total"] == 1


def test_filter_borrowed_date_range(client: TestClient):
    r1, _ = _reader_with_card(client, "T16-D1")
    _title_with_item(client, "T16-B7")
    _borrow(client, {"reader_id": r1, "barcode": "T16-B7"})

    inside = client.get(
        f"{BASE}/loans?borrowed_from=2026-09-01&borrowed_to=2026-10-02", headers=LIBS
    ).json()
    assert inside["total"] == 1

    outside = client.get(f"{BASE}/loans?borrowed_from=2026-10-02", headers=LIBS).json()
    assert outside["total"] == 0


# ---------------------------------------------------------------- 详情 / 归属
def test_get_loan_detail_and_permissions(client: TestClient):
    r1, _ = _reader_with_card(client, "T16-G1")
    r2, _ = _reader_with_card(client, "T16-G2")
    _title_with_item(client, "T16-B8")
    loan = _borrow(client, {"reader_id": r1, "barcode": "T16-B8"}).json()

    detail = client.get(f"{BASE}/loans/{loan['loan_id']}", headers=LIBS).json()
    assert detail["loan_id"] == loan["loan_id"]
    assert detail["reader_no"] == "T16-G1"

    own = client.get(f"{BASE}/loans/{loan['loan_id']}", headers={"X-User-Id": str(r1)})
    assert own.status_code == 200

    other = client.get(f"{BASE}/loans/{loan['loan_id']}", headers={"X-User-Id": str(r2)})
    assert other.status_code == 403

    missing = client.get(f"{BASE}/loans/999999", headers=LIBS)
    assert missing.status_code == 404


def test_reader_query_forces_own_loans(client: TestClient):
    r1, _ = _reader_with_card(client, "T16-M1")
    r2, _ = _reader_with_card(client, "T16-M2")
    _title_with_item(client, "T16-B9")
    _borrow(client, {"reader_id": r1, "barcode": "T16-B9"})

    mine = client.get(f"{BASE}/loans/readers/me/loans", headers={"X-User-Id": str(r1)}).json()
    assert mine["total"] == 1

    other = client.get(
        f"{BASE}/loans/readers/me/loans", headers={"X-User-Id": str(r2)}
    ).json()
    assert other["total"] == 0

    explicit = client.get(f"{BASE}/loans?reader_id={r1}", headers={"X-User-Id": str(r1)})
    assert explicit.status_code == 200

    forbidden = client.get(f"{BASE}/loans?reader_id={r2}", headers={"X-User-Id": str(r1)})
    assert forbidden.status_code == 403


def test_me_loans_requires_reader_role(client: TestClient):
    resp = client.get(f"{BASE}/loans/readers/me/loans", headers=LIBS)
    assert resp.status_code == 403
