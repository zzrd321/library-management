"""T11 认证接口集成测试：登录、当前身份、角色守卫、边界。

依据：团队任务文档 T11（三角色可登录、越权 403）；`docs/api/T10-接口契约-v1.md` §2。

测试库由根 conftest 提供（``library_ms_test``，每例 TRUNCATE）；账号在本用例内自建，
口令统一经 ``hash_password`` 生成，与种子脚本同一算法。
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from src.domain.common.enums import Role
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM
from src.infrastructure.security import create_access_token, hash_password

BASE = "/api/v1"
PASSWORD = "secret123"


@pytest.fixture
def accounts(session):
    """建三个可登录账号 + 一个无口令读者 + 一张有效借阅证。"""
    digest = hash_password(PASSWORD)
    session.add_all(
        [
            SystemAdminORM(
                id=1,
                staff_no="admin",
                name="系统管理员",
                role="SYSTEM_ADMIN",
                password_hash=digest,
                created_at=datetime(2026, 9, 1, 8, 0),
            ),
            LibrarianORM(
                id=1,
                staff_no="lib01",
                name="馆员甲",
                role="LIBRARIAN",
                password_hash=digest,
                created_at=datetime(2026, 9, 1, 8, 0),
            ),
            ReaderORM(
                id=1,
                reader_no="2024001",
                name="王敏",
                reader_category="UNDERGRADUATE",
                registered_at=date(2026, 9, 1),
                password_hash=digest,
            ),
            ReaderORM(
                id=2,
                reader_no="2024002",
                name="无口令读者",
                reader_category="JUNIOR_COLLEGE",
                registered_at=date(2026, 9, 1),
                password_hash=None,
            ),
        ]
    )
    session.flush()
    session.add(
        BorrowCardORM(
            id=1,
            card_no="CARD2026000001",
            reader_id=1,
            status="ACTIVE",
            issued_at=date(2026, 9, 1),
            updated_at=date(2026, 9, 1),
        )
    )
    session.commit()
    return {"password": PASSWORD}


def _login(client: TestClient, account: str, password: str = PASSWORD):
    return client.post(f"{BASE}/auth/login", json={"account": account, "password": password})


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------- 登录成功
@pytest.mark.parametrize(
    ("account", "expected_role", "expected_name"),
    [
        ("admin", "SYSTEM_ADMIN", "系统管理员"),
        ("lib01", "LIBRARIAN", "馆员甲"),
        ("2024001", "READER", "王敏"),
    ],
)
def test_login_success_for_three_roles(client: TestClient, accounts, account, expected_role, expected_name):
    resp = _login(client, account)
    body = resp.json()
    assert resp.status_code == 200, body
    assert set(body) == {"token", "role", "id", "name"}
    assert body["role"] == expected_role
    assert body["name"] == expected_name
    assert body["token"]
    assert "password" not in resp.text.lower()


def test_login_token_is_usable(client: TestClient, accounts):
    token = _login(client, "2024001").json()["token"]
    resp = client.get(f"{BASE}/auth/me", headers=_bearer(token))
    assert resp.status_code == 200, resp.text
    assert resp.json()["reader_no"] == "2024001"


# ---------------------------------------------------------------- 登录失败
def test_login_wrong_password_returns_401(client: TestClient, accounts):
    resp = _login(client, "lib01", "wrong-password")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_login_unknown_account_returns_401(client: TestClient, accounts):
    resp = _login(client, "nobody")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_login_reader_without_password_returns_401(client: TestClient, accounts):
    """password_hash 为 NULL 的读者不可登录（不提示「未设密码」，防枚举）。"""
    resp = _login(client, "2024002")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_login_missing_field_returns_400(client: TestClient, accounts):
    resp = client.post(f"{BASE}/auth/login", json={"account": "lib01"})
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


# ---------------------------------------------------------------- /auth/me
def test_me_reader_includes_reader_and_card_fields(client: TestClient, accounts):
    token = _login(client, "2024001").json()["token"]
    body = client.get(f"{BASE}/auth/me", headers=_bearer(token)).json()
    assert body["role"] == "READER"
    assert body["reader_id"] == 1
    assert body["reader_no"] == "2024001"
    assert body["reader_category"] == "UNDERGRADUATE"
    assert body["card_no"] == "CARD2026000001"
    assert body["card_status"] == "ACTIVE"
    assert body["staff_no"] is None


def test_me_librarian_includes_staff_no(client: TestClient, accounts):
    token = _login(client, "lib01").json()["token"]
    body = client.get(f"{BASE}/auth/me", headers=_bearer(token)).json()
    assert body["staff_no"] == "lib01"
    assert body["reader_id"] is None


def test_me_without_token_returns_401(client: TestClient, accounts):
    resp = client.get(f"{BASE}/auth/me")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_me_with_expired_token_returns_401(client: TestClient, accounts):
    token = create_access_token(
        account_id=1, role=Role.READER, name="王敏", account="2024001", expires_hours=-1
    )
    resp = client.get(f"{BASE}/auth/me", headers=_bearer(token))
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_me_with_malformed_header_returns_401(client: TestClient, accounts):
    resp = client.get(f"{BASE}/auth/me", headers={"Authorization": "Token abc"})
    assert resp.status_code == 401


# ---------------------------------------------------------------- 角色守卫
def test_reader_token_cannot_create_title(client: TestClient, accounts):
    token = _login(client, "2024001").json()["token"]
    resp = client.post(
        f"{BASE}/titles",
        json={"title": "越权测试", "item_type": "CHINESE_BOOK"},
        headers=_bearer(token),
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "PERMISSION_DENIED"


def test_librarian_token_can_read_titles(client: TestClient, accounts):
    token = _login(client, "lib01").json()["token"]
    resp = client.get(f"{BASE}/titles", headers=_bearer(token))
    assert resp.status_code == 200
    assert set(resp.json()) == {"items", "total", "page", "size"}


# ---------------------------------------------------------------- 兼容与退出
def test_legacy_identity_header_still_works_in_test_env(client: TestClient, accounts):
    resp = client.get(f"{BASE}/titles", headers={"X-Librarian-Id": "1"})
    assert resp.status_code == 200


def test_logout_returns_204(client: TestClient, accounts):
    token = _login(client, "lib01").json()["token"]
    resp = client.post(f"{BASE}/auth/logout", headers=_bearer(token))
    assert resp.status_code == 204
