"""T17 预约接口集成测试。

依据：`docs/api/T10-接口契约-v1.md` §5.5；`docs/team/D-D1-接口适配层草案.md` §3（reservations）。

场景构造：标题下唯一副本被借出（无 AVAILABLE）后，其他读者才能预约（BR-008）。
"""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update

from src.infrastructure.orm_models.reservation import ReservationORM

BASE = "/api/v1"
LIBS = {"X-Librarian-Id": "1"}
ADMIN = {"X-Admin-Id": "1"}


def _reader_with_card(client: TestClient, reader_no: str) -> tuple[int, str]:
    reader = client.post(
        f"{BASE}/readers",
        json={"name": f"读者{reader_no}", "reader_no": reader_no, "reader_category": "UNDERGRADUATE"},
    ).json()
    card = client.post(f"{BASE}/cards", json={"reader_id": reader["reader_id"]}, headers=ADMIN)
    return reader["reader_id"], card.json()["card_no"]


def _title_with_borrowed_item(client: TestClient, barcode: str) -> int:
    title = client.post(
        f"{BASE}/titles", json={"title": "T17 预约书", "item_type": "CHINESE_BOOK"}, headers=LIBS
    ).json()
    client.post(
        f"{BASE}/titles/{title['title_id']}/items",
        json={"barcode": barcode, "location": "C-01", "item_type": "CHINESE_BOOK"},
        headers=LIBS,
    )
    borrower, _ = _reader_with_card(client, f"T17-BR-{barcode}")
    loan = client.post(
        f"{BASE}/loans", json={"reader_id": borrower, "barcode": barcode}, headers=LIBS
    )
    assert loan.status_code == 201, loan.text
    return title["title_id"]


def _reserve(client: TestClient, reader_id: int, title_id: int, role: str = "READER"):
    headers = {"X-User-Id": str(reader_id)} if role == "READER" else {"X-Librarian-Id": "1"}
    return client.post(
        f"{BASE}/reservations",
        json={"title_id": title_id, **({"reader_id": reader_id} if role != "READER" else {})},
        headers=headers,
    )


# ---------------------------------------------------------------- 创建
def test_create_reservation_returns_full_item(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B1")
    reader_id, _ = _reader_with_card(client, "T17-R1")

    resp = _reserve(client, reader_id, title_id)
    body = resp.json()
    assert resp.status_code == 201, body
    assert body["title_id"] == title_id
    assert body["reader_id"] == reader_id
    assert body["status"] == "WAITING"
    assert body["queue_position"] == 1
    assert body["title"] == "T17 预约书"


def test_queue_position_follows_fifo(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B2")
    first, _ = _reader_with_card(client, "T17-Q1")
    second, _ = _reader_with_card(client, "T17-Q2")

    _reserve(client, first, title_id)
    _reserve(client, second, title_id)

    rows = client.get(f"{BASE}/reservations?title_id={title_id}", headers=LIBS).json()
    positions = {row["reader_no"]: row["queue_position"] for row in rows["items"]}
    assert positions == {"T17-Q1": 1, "T17-Q2": 2}


# ---------------------------------------------------------------- 列表
def test_list_reservations_filters(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B3")
    reader_id, _ = _reader_with_card(client, "T17-L1")
    _reserve(client, reader_id, title_id)

    by_reader = client.get(f"{BASE}/reservations?reader_id={reader_id}", headers=LIBS).json()
    assert by_reader["total"] == 1

    by_keyword = client.get(f"{BASE}/reservations?keyword=T17 预约书", headers=LIBS).json()
    assert by_keyword["total"] == 1

    by_status = client.get(f"{BASE}/reservations?status=WAITING", headers=LIBS).json()
    assert by_status["total"] == 1


def test_reader_list_forced_to_self(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B4")
    r1, _ = _reader_with_card(client, "T17-M1")
    r2, _ = _reader_with_card(client, "T17-M2")
    _reserve(client, r1, title_id)

    mine = client.get(f"{BASE}/reservations/me", headers={"X-User-Id": str(r1)}).json()
    assert mine["total"] == 1

    others = client.get(f"{BASE}/reservations/me", headers={"X-User-Id": str(r2)}).json()
    assert others["total"] == 0

    forbidden = client.get(
        f"{BASE}/reservations?reader_id={r2}", headers={"X-User-Id": str(r1)}
    )
    assert forbidden.status_code == 403


# ---------------------------------------------------------------- 取消
def test_cancel_reservation_and_re_reserve(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B5")
    reader_id, _ = _reader_with_card(client, "T17-C1")
    reservation = _reserve(client, reader_id, title_id).json()

    resp = client.post(
        f"{BASE}/reservations/{reservation['reservation_id']}/cancel",
        headers={"X-User-Id": str(reader_id)},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "CANCELLED"
    assert resp.json()["queue_position"] is None

    again = client.post(
        f"{BASE}/reservations/{reservation['reservation_id']}/cancel",
        headers={"X-User-Id": str(reader_id)},
    )
    assert again.status_code == 400

    # 取消后可再次预约同一标题
    re_reserved = _reserve(client, reader_id, title_id)
    assert re_reserved.status_code == 201


def test_reader_cannot_cancel_others(client: TestClient):
    title_id = _title_with_borrowed_item(client, "T17-B6")
    r1, _ = _reader_with_card(client, "T17-X1")
    r2, _ = _reader_with_card(client, "T17-X2")
    reservation = _reserve(client, r1, title_id).json()

    resp = client.post(
        f"{BASE}/reservations/{reservation['reservation_id']}/cancel",
        headers={"X-User-Id": str(r2)},
    )
    assert resp.status_code == 403


# ---------------------------------------------------------------- 过期释放
def test_release_expired_cancels_ready_and_promotes_next(client: TestClient, session):
    title_id = _title_with_borrowed_item(client, "T17-B7")
    first, _ = _reader_with_card(client, "T17-E1")
    second, _ = _reader_with_card(client, "T17-E2")
    r1 = _reserve(client, first, title_id).json()
    r2 = _reserve(client, second, title_id).json()

    # 让 r1 变 READY（模拟到书）并把保留期改到过去
    session.execute(
        update(ReservationORM)
        .where(ReservationORM.id == r1["reservation_id"])
        .values(
            status="READY",
            ready_at=datetime(2026, 9, 26, 12, 0),
            expire_at=datetime(2026, 9, 29, 12, 0),
        )
    )
    session.commit()

    resp = client.post(f"{BASE}/reservations/release-expired", headers=ADMIN)
    assert resp.status_code == 200, resp.text
    assert resp.json()["released"] == 1

    rows = client.get(f"{BASE}/reservations?title_id={title_id}", headers=LIBS).json()
    status_by_reader = {row["reader_no"]: row["status"] for row in rows["items"]}
    assert status_by_reader["T17-E1"] == "CANCELLED"
    assert status_by_reader["T17-E2"] == "READY"  # 顺延下一位


def test_release_expired_requires_admin(client: TestClient):
    resp = client.post(f"{BASE}/reservations/release-expired", headers=LIBS)
    assert resp.status_code == 403
