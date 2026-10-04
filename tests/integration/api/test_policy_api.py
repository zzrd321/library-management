"""规则维护（UC-016 / FR-015/FR-016）集成测试。

依据：specs/14-api-spec.md §2.11；specs/15-test-plan.md。
复用 tests/integration/api/conftest.py 的 client/session fixture（内存库 + 同一 Session 注入），
与 test_circulation_api.py 的读写跨可见性保持一致。
"""

from __future__ import annotations

from sqlalchemy import select

from fastapi.testclient import TestClient

from src.infrastructure.orm_models.fine_rule import FineRuleORM


def test_save_borrow_policy_success(client: TestClient):
    r = client.put(
        "/api/v1/policies/borrow-rules",
        json={"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["category"] == "UNDERGRADUATE"
    assert data["max_books"] == 5
    assert data["loan_days"] == 30
    assert data["updated_at"] is not None


def test_save_borrow_policy_invalid_max_books(client: TestClient):
    r = client.put(
        "/api/v1/policies/borrow-rules",
        json={"category": "UNDERGRADUATE", "max_books": 0, "loan_days": 30},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 400


def test_save_borrow_policy_forbidden_for_librarian(client: TestClient):
    r = client.put(
        "/api/v1/policies/borrow-rules",
        json={"category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"


def test_save_fine_rule_success_yuan_to_cents(client: TestClient, session):
    r = client.put(
        "/api/v1/policies/fine-rules",
        json={"item_type": "CHINESE_BOOK", "daily_rate": 0.25},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["item_type"] == "CHINESE_BOOK"
    assert data["daily_rate"] == 0.25  # 元→元 不变
    assert data["cap"] == 50.0         # 缺省 cap = 50.00 元
    # DB 层校验元→分转换：0.25 元 = 25 分
    orm = session.execute(
        select(FineRuleORM).where(FineRuleORM.item_type == "CHINESE_BOOK")
    ).scalar_one()
    assert orm.daily_rate_cents == 25
    assert orm.cap_cents == 5000


def test_save_fine_rule_default_cap(client: TestClient):
    r = client.put(
        "/api/v1/policies/fine-rules",
        json={"item_type": "FOREIGN_BOOK", "daily_rate": 0.5},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["cap"] == 50.0


def test_save_fine_rule_invalid_param(client: TestClient):
    r = client.put(
        "/api/v1/policies/fine-rules",
        json={"item_type": "FOREIGN_BOOK", "daily_rate": 0.5, "cap": 0.0},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 400


def test_save_fine_rule_forbidden_for_librarian(client: TestClient):
    r = client.put(
        "/api/v1/policies/fine-rules",
        json={"item_type": "CHINESE_BOOK", "daily_rate": 0.25},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"
