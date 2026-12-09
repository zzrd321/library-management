"""T14 借阅证 CRUD 集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.2；
      `specs/13-database-design.md` §4（active_reader_id 生成列：注销后可重办）。

覆盖：办理、列表筛选分页、状态变更（挂失/冻结/恢复）、注销落 CANCELLED（非 deleted）、
      补办（旧证 CANCELLED + 新证 ACTIVE）、角色守卫与边界。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

BASE = "/api/v1"
ADMIN = {"X-Admin-Id": "1"}


def _register_reader(client: TestClient, reader_no: str, name: str = "张三") -> int:
    resp = client.post(
        f"{BASE}/readers",
        json={"name": name, "reader_no": reader_no, "reader_category": "UNDERGRADUATE"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["reader_id"]


def _issue(client: TestClient, reader_id: int):
    return client.post(f"{BASE}/cards", json={"reader_id": reader_id}, headers=ADMIN)


# ---------------------------------------------------------------- 办理
def test_issue_card_returns_card_item(client: TestClient):
    reader_id = _register_reader(client, "T14-1", "钱七")
    resp = _issue(client, reader_id)
    body = resp.json()
    assert resp.status_code == 201, body
    assert body["card_id"] > 0
    assert body["reader_id"] == reader_id
    assert body["reader_no"] == "T14-1"
    assert body["reader_name"] == "钱七"
    assert body["status"] == "ACTIVE"
    assert body["issued_at"] and body["updated_at"]


def test_issue_second_active_card_rejected(client: TestClient):
    reader_id = _register_reader(client, "T14-2")
    _issue(client, reader_id)
    resp = _issue(client, reader_id)
    assert resp.status_code == 409
    assert resp.json()["details"]["reason"] == "ACTIVE_CARD_EXISTS"


def test_issue_card_unknown_reader(client: TestClient):
    resp = _issue(client, 999999)
    assert resp.status_code == 404


def test_issue_card_requires_admin(client: TestClient):
    resp = client.post(f"{BASE}/cards", json={"reader_id": 1}, headers={"X-Librarian-Id": "1"})
    assert resp.status_code == 403


# ---------------------------------------------------------------- 列表
def test_list_cards_filters_and_pagination(client: TestClient):
    r1 = _register_reader(client, "T14-L1", "孙八")
    r2 = _register_reader(client, "T14-L2", "周九")
    _issue(client, r1)
    _issue(client, r2)

    page = client.get(f"{BASE}/cards?page=1&size=1", headers=ADMIN).json()
    assert set(page) == {"items", "total", "page", "size"}
    assert page["total"] == 2 and len(page["items"]) == 1

    by_name = client.get(f"{BASE}/cards?keyword=孙八", headers=ADMIN).json()
    assert by_name["total"] == 1 and by_name["items"][0]["reader_name"] == "孙八"

    by_reader = client.get(f"{BASE}/cards?reader_no=T14-L2", headers=ADMIN).json()
    assert by_reader["total"] == 1 and by_reader["items"][0]["reader_no"] == "T14-L2"

    by_status = client.get(f"{BASE}/cards?status=ACTIVE", headers=ADMIN).json()
    assert by_status["total"] == 2


def test_list_cards_requires_admin(client: TestClient):
    resp = client.get(f"{BASE}/cards", headers={"X-User-Id": "1"})
    assert resp.status_code == 403


# ---------------------------------------------------------------- 状态变更
def test_patch_card_status_lifecycle(client: TestClient):
    reader_id = _register_reader(client, "T14-P1")
    card = _issue(client, reader_id).json()
    card_id = card["card_id"]

    lost = client.patch(f"{BASE}/cards/{card_id}", json={"status": "LOST"}, headers=ADMIN)
    assert lost.status_code == 200
    assert lost.json()["status"] == "LOST"

    frozen = client.patch(f"{BASE}/cards/{card_id}", json={"status": "FROZEN"}, headers=ADMIN)
    # LOST 不能直接冻结（只允许 ACTIVE→LOST/FROZEN），应 400
    assert frozen.status_code == 400
    assert frozen.json()["code"] == "VALIDATION_FAILED"

    back = client.patch(f"{BASE}/cards/{card_id}", json={"status": "ACTIVE"}, headers=ADMIN)
    assert back.status_code == 200
    assert back.json()["status"] == "ACTIVE"


def test_patch_status_cannot_cancel(client: TestClient):
    reader_id = _register_reader(client, "T14-P2")
    card_id = _issue(client, reader_id).json()["card_id"]
    resp = client.patch(f"{BASE}/cards/{card_id}", json={"status": "CANCELLED"}, headers=ADMIN)
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


def test_patch_cancelled_card_cannot_restore(client: TestClient):
    reader_id = _register_reader(client, "T14-P3")
    card_id = _issue(client, reader_id).json()["card_id"]
    assert client.delete(f"{BASE}/cards/{card_id}", headers=ADMIN).status_code == 204

    resp = client.patch(f"{BASE}/cards/{card_id}", json={"status": "ACTIVE"}, headers=ADMIN)
    assert resp.status_code == 400


# ---------------------------------------------------------------- 注销 / 补办
def test_cancel_card_sets_cancelled_and_allows_reissue(client: TestClient):
    reader_id = _register_reader(client, "T14-C1")
    first = _issue(client, reader_id).json()

    resp = client.delete(f"{BASE}/cards/{first['card_id']}", headers=ADMIN)
    assert resp.status_code == 204

    cancelled = client.get(f"{BASE}/cards?status=CANCELLED", headers=ADMIN).json()
    assert cancelled["total"] == 1
    assert cancelled["items"][0]["card_no"] == first["card_no"]

    # 注销后同一读者可重办（active_reader_id 生成列为 NULL）
    again = _issue(client, reader_id)
    assert again.status_code == 201, again.text
    assert again.json()["card_no"] != first["card_no"]


def test_reissue_card_creates_new_and_cancels_old(client: TestClient):
    reader_id = _register_reader(client, "T14-R1")
    old = _issue(client, reader_id).json()

    resp = client.post(f"{BASE}/cards/{old['card_id']}/reissue", headers=ADMIN)
    body = resp.json()
    assert resp.status_code == 201, body
    assert body["card_id"] != old["card_id"]
    assert body["status"] == "ACTIVE"
    assert body["card_no"] != old["card_no"]

    cancelled = client.get(f"{BASE}/cards?status=CANCELLED", headers=ADMIN).json()
    assert cancelled["total"] == 1
    assert cancelled["items"][0]["card_id"] == old["card_id"]

    active = client.get(f"{BASE}/cards?status=ACTIVE", headers=ADMIN).json()
    assert active["total"] == 1
    assert active["items"][0]["card_id"] == body["card_id"]


def test_reissue_unknown_card(client: TestClient):
    resp = client.post(f"{BASE}/cards/999999/reissue", headers=ADMIN)
    assert resp.status_code == 404


def test_reissue_requires_admin(client: TestClient):
    reader_id = _register_reader(client, "T14-R2")
    card_id = _issue(client, reader_id).json()["card_id"]
    resp = client.post(f"{BASE}/cards/{card_id}/reissue", headers={"X-Librarian-Id": "1"})
    assert resp.status_code == 403
