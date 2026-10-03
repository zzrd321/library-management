"""T-01 冒烟测试：/health 返回 200。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.main import app


def test_health_returns_200() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
