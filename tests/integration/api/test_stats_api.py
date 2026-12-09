"""T20 统计接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.9；`docs/team/D-D1-接口适配层草案.md` §3（stats）。

覆盖：总览指标、趋势序列、热门图书、分类占比、逾期清单；读者访问一律 403。
"""

from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import update

from src.infrastructure.orm_models.loan import LoanORM

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _seed_one_loan(client: TestClient) -> int:
    reader = client.post(
        f"{BASE}/readers",
        json={"name": "统计读者", "reader_no": "T20-R1", "reader_category": "UNDERGRADUATE"},
    ).json()
    client.post(f"{BASE}/cards", json={"reader_id": reader["reader_id"]}, headers=ADMIN)
    title = client.post(
        f"{BASE}/titles", json={"title": "统计图书", "item_type": "CHINESE_BOOK"}, headers=LIBS
    ).json()
    client.post(
        f"{BASE}/titles/{title['title_id']}/items",
        json={"barcode": "T20-B1", "location": "E-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    loan = client.post(
        f"{BASE}/loans", json={"reader_id": reader["reader_id"], "barcode": "T20-B1"}, headers=LIBS
    ).json()
    return loan["loan_id"]


def test_overview_counts(client: TestClient):
    loan_id = _seed_one_loan(client)

    body = client.get(f"{BASE}/stats/overview", headers=LIBS).json()
    assert body["reader_count"] == 1
    assert body["title_count"] == 1
    assert body["item_count"] == 1
    assert body["available_item_count"] == 0
    assert body["active_loans"] == 1
    assert body["today_borrowed"] == 1  # FixedClock 2026-10-01
    assert body["today_returned"] == 0
    assert body["overdue_loans"] == 0
    assert body["generated_at"]


def test_trend_series_length(client: TestClient):
    _seed_one_loan(client)
    rows = client.get(f"{BASE}/stats/trend?days=7", headers=LIBS).json()
    assert len(rows) == 7
    assert set(rows[0]) == {"date", "borrowed", "returned"}
    assert rows[-1]["date"] == "2026-10-01"
    assert rows[-1]["borrowed"] == 1


def test_top_books_and_categories(client: TestClient):
    _seed_one_loan(client)

    books = client.get(f"{BASE}/stats/top-books?limit=5", headers=LIBS).json()
    assert len(books) == 1
    assert books[0]["title"] == "统计图书"
    assert books[0]["borrow_count"] == 1
    assert set(books[0]) == {"title_id", "title", "authors", "item_type", "borrow_count"}

    categories = client.get(f"{BASE}/stats/categories", headers=LIBS).json()
    assert categories == [{"item_type": "CHINESE_BOOK", "borrow_count": 1}]


def test_overdue_list(client: TestClient, session):
    loan_id = _seed_one_loan(client)
    session.execute(
        update(LoanORM).where(LoanORM.id == loan_id).values(due_date=date(2026, 9, 20))
    )
    session.commit()

    rows = client.get(f"{BASE}/stats/overdue?limit=5", headers=LIBS).json()
    assert len(rows) == 1
    row = rows[0]
    assert row["loan_id"] == loan_id
    assert row["overdue_days"] == 11
    assert row["reader_no"] == "T20-R1"
    assert set(row) == {
        "loan_id",
        "reader_id",
        "reader_no",
        "reader_name",
        "item_barcode",
        "title",
        "due_date",
        "overdue_days",
        "estimated_fine",
    }


def test_reader_forbidden_on_all_stats(client: TestClient):
    headers = {"X-User-Id": "1"}
    for path in ("overview", "trend", "top-books", "categories", "overdue"):
        resp = client.get(f"{BASE}/stats/{path}", headers=headers)
        assert resp.status_code == 403, path
        assert resp.json()["code"] == "PERMISSION_DENIED"


def test_trend_days_validation(client: TestClient):
    resp = client.get(f"{BASE}/stats/trend?days=0", headers=LIBS)
    assert resp.status_code == 400
