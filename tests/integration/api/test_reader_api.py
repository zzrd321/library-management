"""读者注册 API 集成测试（UC-001 / TC-001）。

依据：specs/15-test-plan.md TC-001（注册读者成功）、TC-014（越权，本文件仅覆盖读者侧）。
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_payload(**overrides) -> dict:
    payload = {
        "name": "张三",
        "reader_category": "UNDERGRADUATE",
        "reader_no": "20260001",
    }
    payload.update(overrides)
    return payload


def test_register_reader_success(client: TestClient):
    resp = client.post("/api/v1/readers", json=_register_payload())
    assert resp.status_code == 201
    data = resp.json()
    assert data["reader_no"] == "20260001"
    assert data["reader_category"] == "UNDERGRADUATE"
    assert data["name"] == "张三"
    assert data["reader_id"] > 0
    assert data["registered_at"] == "2026-10-01"


def test_register_duplicate_reader_no(client: TestClient):
    client.post("/api/v1/readers", json=_register_payload())
    resp = client.post("/api/v1/readers", json=_register_payload())
    # T13 起：业务唯一键冲突与 MySQL 1062 同口径 → 409 DUPLICATE_KEY
    assert resp.status_code == 409
    assert resp.json()["code"] == "DUPLICATE_KEY"


def test_register_invalid_category(client: TestClient):
    resp = client.post(
        "/api/v1/readers", json=_register_payload(reader_category="NOT_A_CATEGORY")
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


def test_register_missing_required(client: TestClient):
    # 缺少 name 与 reader_category → 请求校验失败 → 400 VALIDATION_FAILED（T10 契约）
    resp = client.post("/api/v1/readers", json={"reader_no": "x"})
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"
