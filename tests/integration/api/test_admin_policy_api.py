"""T19 规则与管理员接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.7 / §5.8。

覆盖：规则查询（5+5 条）、管理员列表分页、新增账号可登录、逻辑删除后无法登录。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

BASE = "/api/v1"
ADMIN = {"X-Admin-Id": "1"}
LIBS = {"X-Librarian-Id": "1"}


# ---------------------------------------------------------------- 规则查询
def test_list_borrow_policies(client: TestClient):
    resp = client.get(f"{BASE}/policies/borrow-rules", headers=ADMIN)
    body = resp.json()
    assert resp.status_code == 200, body
    assert len(body) == 5
    row = body[0]
    assert set(row) == {"category", "max_books", "loan_days", "updated_at"}
    categories = {item["category"] for item in body}
    assert "UNDERGRADUATE" in categories and "TEACHER" in categories


def test_list_fine_rules(client: TestClient):
    resp = client.get(f"{BASE}/policies/fine-rules", headers=ADMIN)
    body = resp.json()
    assert resp.status_code == 200, body
    assert len(body) == 5
    assert set(body[0]) == {"item_type", "daily_rate", "cap", "updated_at"}


def test_policies_require_admin(client: TestClient):
    assert client.get(f"{BASE}/policies/borrow-rules", headers=LIBS).status_code == 403
    assert client.get(f"{BASE}/policies/fine-rules", headers=LIBS).status_code == 403


# ---------------------------------------------------------------- 管理员
def test_list_admins_pagination(client: TestClient):
    for i in range(3):
        client.post(
            f"{BASE}/admins",
            json={"staff_no": f"A19-{i}", "name": f"馆员{i}", "password": "lib12345"},
            headers=ADMIN,
        )

    body = client.get(f"{BASE}/admins?page=1&size=2", headers=ADMIN).json()
    assert set(body) == {"items", "total", "page", "size"}
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert set(body["items"][0]) == {"admin_id", "staff_no", "name", "role", "created_at", "deleted"}


def test_created_admin_can_login_and_deleted_cannot(client: TestClient):
    created = client.post(
        f"{BASE}/admins",
        json={"staff_no": "A19-LOGIN", "name": "可登录馆员", "password": "secret123"},
        headers=ADMIN,
    ).json()

    login = client.post(
        f"{BASE}/auth/login", json={"account": "A19-LOGIN", "password": "secret123"}
    )
    assert login.status_code == 200, login.text
    assert login.json()["role"] == "LIBRARIAN"
    assert login.json()["id"] == created["admin_id"]

    assert client.delete(f"{BASE}/admins/{created['admin_id']}", headers=ADMIN).status_code == 204

    assert (
        client.post(
            f"{BASE}/auth/login", json={"account": "A19-LOGIN", "password": "secret123"}
        ).status_code
        == 401
    )

    rows = client.get(f"{BASE}/admins?keyword=A19-LOGIN", headers=ADMIN).json()
    assert rows["total"] == 0


def test_delete_unknown_admin(client: TestClient):
    resp = client.delete(f"{BASE}/admins/999999", headers=ADMIN)
    assert resp.status_code == 404


def test_admin_management_requires_admin(client: TestClient):
    assert client.get(f"{BASE}/admins", headers=LIBS).status_code == 403
    assert client.delete(f"{BASE}/admins/1", headers=LIBS).status_code == 403


def test_add_admin_rejects_system_admin_role(client: TestClient):
    resp = client.post(
        f"{BASE}/admins",
        json={
            "staff_no": "A19-SA",
            "name": "伪管理员",
            "password": "lib12345",
            "role": "SYSTEM_ADMIN",
        },
        headers=ADMIN,
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"
