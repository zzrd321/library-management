"""借阅证办理 API 集成测试（UC-002 / TC-002 / TC-014）。

依据：specs/15-test-plan.md TC-002（办证成功）、TC-014（越权）。
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_reader(client: TestClient, reader_no: str = "20260001", category: str = "UNDERGRADUATE"):
    return client.post(
        "/api/v1/readers",
        json={"name": "张三", "reader_category": category, "reader_no": reader_no},
    )


def test_issue_card_success(client: TestClient):
    reg = _register_reader(client)
    reader_id = reg.json()["reader_id"]
    resp = client.post(
        "/api/v1/cards",
        json={"reader_id": reader_id},
        headers={"X-Admin-Id": "1"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "ACTIVE"
    assert data["card_no"].startswith("CARD2026")
    assert data["issued_at"] == "2026-10-01"


def test_issue_card_reader_not_found(client: TestClient):
    resp = client.post(
        "/api/v1/cards",
        json={"reader_id": 99999},
        headers={"X-Admin-Id": "1"},
    )
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_issue_card_duplicate_active(client: TestClient):
    reg = _register_reader(client)
    reader_id = reg.json()["reader_id"]
    headers = {"X-Admin-Id": "1"}
    first = client.post("/api/v1/cards", json={"reader_id": reader_id}, headers=headers)
    assert first.status_code == 201
    second = client.post("/api/v1/cards", json={"reader_id": reader_id}, headers=headers)
    assert second.status_code == 409
    assert second.json()["code"] == "ACTIVE_CARD_EXISTS"


def test_issue_card_no_admin_header(client: TestClient):
    reg = _register_reader(client)
    reader_id = reg.json()["reader_id"]
    resp = client.post("/api/v1/cards", json={"reader_id": reader_id})
    # T11：未携带任何凭据 → 401 UNAUTHORIZED（401 未认证 / 403 已认证但越权）
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_issue_card_reader_role_forbidden(client: TestClient):
    reg = _register_reader(client)
    reader_id = reg.json()["reader_id"]
    resp = client.post(
        "/api/v1/cards",
        json={"reader_id": reader_id},
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "PERMISSION_DENIED"


def test_issue_card_ambiguous_identity(client: TestClient):
    reg = _register_reader(client)
    reader_id = reg.json()["reader_id"]
    resp = client.post(
        "/api/v1/cards",
        json={"reader_id": reader_id},
        headers={"X-User-Id": "1", "X-Admin-Id": "1"},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "AMBIGUOUS_IDENTITY"
