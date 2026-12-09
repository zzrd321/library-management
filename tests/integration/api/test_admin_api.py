"""添加图书管理员（UC-004 / FR-004）集成测试。

依据：specs/14-api-spec.md §2.2；specs/03-use-cases.md UC-004。
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_add_librarian_success(client: TestClient):
    r = client.post(
        "/api/v1/admins",
        json={"staff_no": "L001", "name": "李四", "password": "lib12345"},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["admin_id"] > 0
    assert data["staff_no"] == "L001"
    assert data["name"] == "李四"
    assert data["role"] == "LIBRARIAN"


def test_add_librarian_duplicate_staff_no(client: TestClient):
    client.post(
        "/api/v1/admins",
        json={"staff_no": "L002", "name": "王五", "password": "lib12345"},
        headers={"X-Admin-Id": "1"},
    )
    r = client.post(
        "/api/v1/admins",
        json={"staff_no": "L002", "name": "赵六", "password": "lib12345"},
        headers={"X-Admin-Id": "1"},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "DUPLICATE_KEY"


def test_add_librarian_forbidden_for_librarian(client: TestClient):
    r = client.post(
        "/api/v1/admins",
        json={"staff_no": "L003", "name": "钱七", "password": "lib12345"},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 403
    assert r.json()["code"] == "PERMISSION_DENIED"

