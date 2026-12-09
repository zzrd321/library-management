"""图书编目 API 集成测试（UC-006 / UC-008 / UC-010）。

依据：specs/15-test-plan.md；specs/14-api-spec.md §2.3/§2.9/§2.10。
依赖 tests/integration/api/conftest.py 的 client / session / seed fixture。
"""

from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient

from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl


def _create_title(client: TestClient, item_type: str = "CHINESE_BOOK", **overrides) -> dict:
    payload = {
        "title": "Python 编程",
        "authors": "Guido",
        "isbn": "9781234567890",
        "publisher": "O'Reilly",
        "category_code": "TP",
        "item_type": item_type,
    }
    payload.update(overrides)
    resp = client.post(
        "/api/v1/titles",
        json=payload,
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _add_item(client: TestClient, title_id: int, barcode: str = "BC001", **overrides) -> TestClient:
    payload = {
        "barcode": barcode,
        "location": "A-1",
        "item_type": "CHINESE_BOOK",
    }
    payload.update(overrides)
    return client.post(
        f"/api/v1/titles/{title_id}/items",
        json=payload,
        headers={"X-Librarian-Id": "1"},
    )


def test_create_title_success(client: TestClient):
    data = _create_title(client)
    assert data["title_id"] > 0
    assert data["title"] == "Python 编程"
    assert data["item_type"] == "CHINESE_BOOK"
    # 方案 A：TitleView 不含 status 字段
    assert "status" not in data


def test_create_title_missing_required(client: TestClient):
    # 缺 title / item_type → 请求校验失败 → 400 VALIDATION_FAILED（T10 契约：不再返回 422）
    resp = client.post("/api/v1/titles", json={}, headers={"X-Librarian-Id": "1"})
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


def test_create_title_invalid_item_type(client: TestClient):
    resp = client.post(
        "/api/v1/titles",
        json={"title": "x", "item_type": "BAD_TYPE"},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


def test_create_title_as_reader_forbidden(client: TestClient):
    resp = client.post(
        "/api/v1/titles",
        json={"title": "x", "item_type": "CHINESE_BOOK"},
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 403


def test_add_item_success(client: TestClient):
    title = _create_title(client)
    resp = _add_item(client, title["title_id"])
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["status"] == "AVAILABLE"
    assert data["title_id"] == title["title_id"]
    assert data["barcode"] == "BC001"


def test_add_item_duplicate_barcode(client: TestClient):
    title = _create_title(client)
    _add_item(client, title["title_id"], barcode="BC001")
    resp = _add_item(client, title["title_id"], barcode="BC001")
    # T13 起统一为 409 DUPLICATE_KEY（与 MySQL 1062 同口径）
    assert resp.status_code == 409
    assert resp.json()["code"] == "DUPLICATE_KEY"


def test_add_item_type_mismatch(client: TestClient):
    title = _create_title(client, item_type="CHINESE_BOOK")
    resp = _add_item(client, title["title_id"], item_type="CHINESE_MAGAZINE")
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


def test_add_item_title_not_found(client: TestClient):
    resp = _add_item(client, 999999)
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_add_item_language_mismatch(client: TestClient):
    # FOREIGN_BOOK 传 language=CHINESE → 400
    title = _create_title(client, item_type="FOREIGN_BOOK")
    resp = _add_item(
        client, title["title_id"], barcode="BCF1", item_type="FOREIGN_BOOK", language="CHINESE"
    )
    assert resp.status_code == 400


def test_search_success(client: TestClient):
    title = _create_title(client, title="Python 编程入门")
    _add_item(client, title["title_id"], barcode="BC001")
    resp = client.get(
        "/api/v1/titles",
        params={"keyword": "Python"},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    matched = [i for i in data["items"] if i["title_id"] == title["title_id"]]
    assert matched
    assert matched[0]["available_count"] == 1


def test_search_no_match(client: TestClient):
    resp = client.get(
        "/api/v1/titles",
        params={"keyword": "zzz_no_such_book"},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 200
    assert resp.json()["items"] == []


def test_search_available_count(client: TestClient, session):
    title = _create_title(client, title="统计学习")
    for bc in ("BCA", "BCB", "BCC"):
        _add_item(client, title["title_id"], barcode=bc)

    # 规格描述"3 副本、1 个 BORROWED、available_count=1"存在算术不一致
    # （正确逻辑下 available_count = 3 - 借出数）。按最终断言值 1 实现：
    # 将其中 2 个副本置为 BORROWED，使 available_count == 1。
    item_repo = LibraryItemRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    for bc in ("BCA", "BCB"):
        it = item_repo.get_by_barcode(bc)
        it.mark_borrowed()
        item_repo.save(it)
    session.commit()

    resp = client.get(
        "/api/v1/titles",
        params={"keyword": "统计学习"},
        headers={"X-Librarian-Id": "1"},
    )
    assert resp.status_code == 200
    matched = [i for i in resp.json()["items"] if i["title_id"] == title["title_id"]]
    assert matched
    assert matched[0]["available_count"] == 1


def test_search_reader_can_access(client: TestClient):
    resp = client.get(
        "/api/v1/titles", params={"keyword": "x"}, headers={"X-User-Id": "1"}
    )
    assert resp.status_code == 200


def test_search_no_identity_forbidden(client: TestClient):
    resp = client.get("/api/v1/titles", params={"keyword": "x"})
    # T11：未携带凭据 → 401 UNAUTHORIZED
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"
