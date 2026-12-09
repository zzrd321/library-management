"""T10/T12 契约测试：统一错误体、400 校验、MySQL 错误映射。

依据：团队任务文档「错误码约定」；specs/14-api-spec.md §1.3。

不依赖数据库：错误映射发生在异常处理器层，因此本文件在 A 完成 MySQL 改造前后都稳定，
也不受 SQLite/MySQL 差异影响（errno 由模拟的 DBAPI 异常提供）。
"""

from __future__ import annotations

from typing import Type

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError

from src.api.error_handlers import register_error_handlers
from src.main import app


class _FakeDBAPIError(Exception):
    """模拟 PyMySQL 异常：``args = (errno, message)``。"""


def _error_client(exc_type: Type[DBAPIError], errno: int, message: str) -> TestClient:
    """构造仅暴露「抛数据库异常」接口的测试应用。"""
    exc = exc_type("SQL", {}, _FakeDBAPIError(errno, message))

    fake_app = FastAPI()
    register_error_handlers(fake_app)

    @fake_app.get("/boom")
    def _boom():  # pragma: no cover - 仅作为异常触发点
        raise exc

    return TestClient(fake_app, raise_server_exceptions=False)


# ---------- MySQL 错误码映射（T12） ----------

def test_duplicate_key_maps_to_409():
    client = _error_client(
        IntegrityError, 1062, "Duplicate entry 'B0001' for key 'items.uq_items_barcode'"
    )
    resp = client.get("/boom")
    body = resp.json()
    assert resp.status_code == 409
    assert body["code"] == "DUPLICATE_KEY"
    assert body["details"]["mysql_errno"] == 1062
    assert body["details"]["key"] == "items.uq_items_barcode"


def test_fk_delete_restrict_maps_to_409():
    client = _error_client(
        IntegrityError,
        1451,
        "Cannot delete or update a parent row: a foreign key constraint fails "
        "(`library_ms`.`items`, CONSTRAINT `fk_items_title` FOREIGN KEY (`title_id`) "
        "REFERENCES `book_titles` (`id`))",
    )
    resp = client.get("/boom")
    assert resp.status_code == 409
    assert resp.json()["code"] == "FK_CONSTRAINT"
    assert resp.json()["details"]["constraint"] == "fk_items_title"


def test_fk_missing_parent_maps_to_400():
    client = _error_client(IntegrityError, 1452, "Cannot add or update a child row")
    resp = client.get("/boom")
    assert resp.status_code == 400
    assert resp.json()["code"] == "FK_CONSTRAINT"


@pytest.mark.parametrize("errno", [1213, 1205])
def test_lock_conflicts_map_to_503_with_retry_after(errno: int):
    client = _error_client(OperationalError, errno, "Deadlock found when trying to get lock")
    resp = client.get("/boom")
    assert resp.status_code == 503
    assert resp.json()["code"] == "RETRY_LATER"
    assert resp.headers["Retry-After"] == "1"


def test_unknown_database_error_maps_to_500():
    client = _error_client(DBAPIError, 9999, "unknown driver failure")
    resp = client.get("/boom")
    assert resp.status_code == 500
    assert resp.json()["code"] == "INTERNAL_ERROR"
    assert resp.json()["details"] == {}


# ---------- 统一错误体与 400 校验（T10） ----------

def test_request_validation_returns_400_contract_body():
    client = TestClient(app)
    resp = client.post("/api/v1/readers", json={})
    body = resp.json()
    assert resp.status_code == 400
    assert body["code"] == "VALIDATION_FAILED"
    assert body["message"]
    assert body["details"]["errors"]


def test_unknown_route_returns_not_found_contract_body():
    client = TestClient(app)
    resp = client.get("/api/v1/not-exists")
    body = resp.json()
    assert resp.status_code == 404
    assert body["code"] == "NOT_FOUND"


def test_method_not_allowed_returns_contract_body():
    client = TestClient(app)
    resp = client.put("/health")
    body = resp.json()
    assert resp.status_code == 405
    assert body["code"] == "METHOD_NOT_ALLOWED"


def test_pagination_size_upper_bound_returns_400():
    client = TestClient(app)
    resp = client.get("/api/v1/titles?size=101", headers={"X-User-Id": "1"})
    body = resp.json()
    assert resp.status_code == 400
    assert body["code"] == "VALIDATION_FAILED"
