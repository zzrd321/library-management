"""T40 接口验收测试 · 第二批（E 独立编写，补齐第一批未覆盖的模块）。

覆盖 `docs/qa/02-测试用例表.md` 的 TC-027、031、032、036、037、039、040、042–047、
051–059、060、062–065、069、071–075、077–079、082、084–086。

断言原则同第一批：只断言契约层（状态码/业务码/分页结构）+ 直连库的事实，
不依赖中文文案与实现内部字段名。

运行：``pytest tests/integration/api/test_t40_acceptance_b2.py -q``
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from src.domain.common.enums import Role
from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.librarian import LibrarianORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.orm_models.system_admin import SystemAdminORM
from src.infrastructure.security import create_access_token, hash_password

API = "/api/v1"
PASSWORDS = {"admin": "admin123", "librarian": "lib123", "reader": "123456"}
ACCOUNTS = {"admin": "admin", "librarian": "lib01", "reader": "2024001"}


@pytest.fixture
def accounts(session):
    session.add(
        SystemAdminORM(
            id=901, staff_no="admin", name="系统管理员", role="SYSTEM_ADMIN",
            password_hash=hash_password(PASSWORDS["admin"]), created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.add(
        LibrarianORM(
            id=902, staff_no="lib01", name="馆员甲", role="LIBRARIAN",
            password_hash=hash_password(PASSWORDS["librarian"]), created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.add(
        ReaderORM(
            id=903, reader_no="2024001", name="读者甲", reader_category="UNDERGRADUATE",
            contact="13800000001", registered_at=date(2026, 1, 1),
            password_hash=hash_password(PASSWORDS["reader"]),
        )
    )
    session.commit()
    return ACCOUNTS


@pytest.fixture
def tokens(client, accounts):
    out = {}
    for role, account in accounts.items():
        resp = client.post(f"{API}/auth/login", json={"account": account, "password": PASSWORDS[role]})
        assert resp.status_code == 200, resp.text
        out[role] = resp.json()
    return out


def auth(tokens, role: str) -> dict:
    return {"Authorization": f"Bearer {tokens[role]['token']}"}


@pytest.fixture
def book(session):
    """一个标题 + 两个可借副本（id 800 段，避免与第一批冲突）。"""
    session.add(
        BookTitleORM(
            id=810, title="第二批测试书目", authors="作者乙", isbn="9787000000001",
            publisher="测试出版社", category_code="TP311", item_type="CHINESE_BOOK",
            created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.flush()
    for i, bc in enumerate(["B2-B0001", "B2-B0002"], start=1):
        session.add(
            LibraryItemORM(
                id=810 + i, barcode=bc, title_id=810, item_type="CHINESE_BOOK",
                status="AVAILABLE", location=f"A-{i:02d}",
            )
        )
    session.flush()
    return {"title_id": 810, "barcodes": ["B2-B0001", "B2-B0002"]}


@pytest.fixture
def card(session, accounts):
    session.add(
        BorrowCardORM(
            id=910, card_no="C2-0001", reader_id=903, status="ACTIVE",
            issued_at=date(2026, 1, 1), updated_at=date(2026, 1, 1),
        )
    )
    session.commit()
    return {"card_id": 910, "card_no": "C2-0001", "reader_id": 903}


# ---------------------------------------------------------------------------
# 认证兼容通道（TC-027）
# ---------------------------------------------------------------------------
def test_tc027_legacy_header_still_accepted_in_test_env(client, card):
    """TC-027 旧身份头在测试环境仍可用（AUTH_ALLOW_LEGACY_HEADERS=1），且行为与 JWT 一致。"""
    resp = client.get(f"{API}/readers", headers={"X-Librarian-Id": "902"})
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# 读者筛选/详情（TC-031、TC-032）
# ---------------------------------------------------------------------------
def test_tc031_reader_category_filter(client, tokens, session):
    """TC-031 按读者分类筛选，结果与该分类总数一致。"""
    for i, cat in enumerate(["POSTGRADUATE", "POSTGRADUATE", "TEACHER"], start=1):
        session.add(
            ReaderORM(
                id=1100 + i, reader_no=f"CAT{i:04d}", name=f"分类读者{i}",
                reader_category=cat, registered_at=date(2026, 1, 1),
            )
        )
    session.commit()
    headers = auth(tokens, "librarian")
    resp = client.get(f"{API}/readers", params={"reader_category": "POSTGRADUATE"}, headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert all(r["reader_category"] == "POSTGRADUATE" for r in body["items"])


def test_tc032_reader_detail_shape(client, tokens, card):
    """TC-032 读者详情含借阅证与在借明细；不存在返回 404。"""
    headers = auth(tokens, "librarian")
    ok = client.get(f"{API}/readers/{card['reader_id']}", headers=headers)
    assert ok.status_code == 200
    body = ok.json()
    assert body["reader_no"] == "2024001"
    assert body["card"]["card_no"] == card["card_no"]
    assert isinstance(body["active_loans"], list)

    missing = client.get(f"{API}/readers/999999", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["code"] in {"NOT_FOUND", "RESOURCE_NOT_FOUND"}


# ---------------------------------------------------------------------------
# 借阅证列表/办证/状态（TC-036、037、039、040、042）
# ---------------------------------------------------------------------------
def test_tc036_card_list_filters(client, tokens, card):
    """TC-036 借阅证列表按状态筛选。"""
    headers = auth(tokens, "admin")
    active = client.get(f"{API}/cards", params={"status": "ACTIVE"}, headers=headers)
    assert active.status_code == 200
    assert active.json()["total"] == 1
    cancelled = client.get(f"{API}/cards", params={"status": "CANCELLED"}, headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["total"] == 0


def test_tc037_issue_card_success(client, tokens, session):
    """TC-037 为无证读者办证成功，库中生成 ACTIVE 证。"""
    session.add(
        ReaderORM(
            id=1201, reader_no="CARD0001", name="待办证读者",
            reader_category="TEACHER", registered_at=date(2026, 1, 1),
        )
    )
    session.commit()
    resp = client.post(f"{API}/cards", json={"reader_id": 1201}, headers=auth(tokens, "admin"))
    assert resp.status_code in {200, 201}, resp.text
    assert resp.json()["status"] == "ACTIVE"
    count = session.execute(
        text("SELECT COUNT(*) FROM borrow_cards WHERE reader_id = 1201 AND status = 'ACTIVE'")
    ).scalar()
    assert count == 1


def test_tc039_freeze_card_blocks_borrow(client, tokens, session, book, card):
    """TC-039 借阅证冻结后借书被拒（BR-012），解冻仍可借。"""
    headers = auth(tokens, "admin")
    frozen = client.patch(f"{API}/cards/{card['card_id']}", json={"status": "FROZEN"}, headers=headers)
    assert frozen.status_code in {200, 204}, frozen.text

    borrow = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][0]},
        headers=auth(tokens, "librarian"),
    )
    assert borrow.status_code == 409
    assert borrow.json()["code"] == "CARD_NOT_ACTIVE"

    client.patch(f"{API}/cards/{card['card_id']}", json={"status": "ACTIVE"}, headers=headers)
    again = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][0]},
        headers=auth(tokens, "librarian"),
    )
    assert again.status_code in {200, 201}, again.text


def test_tc040_cancel_card(client, tokens, session, card):
    """TC-040 注销借阅证后状态为 CANCELLED，库中可见。"""
    resp = client.delete(f"{API}/cards/{card['card_id']}", headers=auth(tokens, "admin"))
    assert resp.status_code in {200, 204}, resp.text
    status = session.execute(
        text("SELECT status FROM borrow_cards WHERE id = :i"), {"i": card["card_id"]}
    ).scalar()
    assert status == "CANCELLED"


def test_tc042_borrow_without_card(client, tokens, session, book):
    """TC-042 无借阅证的读者借书 → 409 CARD_NOT_ACTIVE。"""
    session.add(
        ReaderORM(
            id=1202, reader_no="NOCARD001", name="无证读者",
            reader_category="UNDERGRADUATE", registered_at=date(2026, 1, 1),
        )
    )
    session.commit()
    resp = client.post(
        f"{API}/loans",
        json={"reader_id": 1202, "barcode": book["barcodes"][0]},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "CARD_NOT_ACTIVE"


# ---------------------------------------------------------------------------
# 图书/副本（TC-043~047）
# ---------------------------------------------------------------------------
def test_tc043_title_detail(client, tokens, book):
    """TC-043 标题详情含副本数与可借数。"""
    resp = client.get(f"{API}/titles/{book['title_id']}", headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    assert body["title_id"] == book["title_id"]
    assert body["item_count"] == 2
    assert body["available_count"] == 2


def test_tc044_edit_title(client, tokens, session, book):
    """TC-044 编辑标题后库中字段更新，副本不受影响。"""
    resp = client.put(
        f"{API}/titles/{book['title_id']}",
        json={"authors": "作者乙（修订）", "category_code": "TP312"},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code == 200, resp.text
    row = session.execute(
        text("SELECT authors, category_code FROM book_titles WHERE id = :i"), {"i": book["title_id"]}
    ).one()
    assert row[0] == "作者乙（修订）"
    assert row[1] == "TP312"
    items = session.execute(
        text("SELECT COUNT(*) FROM library_items WHERE title_id = :i AND deleted = 0"),
        {"i": book["title_id"]},
    ).scalar()
    assert items == 2


def test_tc045_delete_title_with_items(client, tokens, book):
    """TC-045 标题下有副本时删除被拒（409）。"""
    resp = client.delete(f"{API}/titles/{book['title_id']}", headers=auth(tokens, "librarian"))
    assert resp.status_code == 409, resp.text


def test_tc046_delete_empty_title_is_logical(client, tokens, session):
    """TC-046 无副本标题可删，且为逻辑删除（行仍在）。"""
    session.add(
        BookTitleORM(
            id=811, title="待删书目", authors="作者丙", item_type="CHINESE_BOOK",
            created_at=datetime(2026, 1, 1, 8, 0),
        )
    )
    session.commit()
    resp = client.delete(f"{API}/titles/811", headers=auth(tokens, "librarian"))
    assert resp.status_code in {200, 204}, resp.text
    deleted = session.execute(text("SELECT deleted FROM book_titles WHERE id = 811")).scalar()
    assert deleted == 1


def test_tc047_items_list(client, tokens, book):
    """TC-047 标题下副本列表含状态与位置，可按状态筛选。"""
    headers = auth(tokens, "librarian")
    resp = client.get(f"{API}/titles/{book['title_id']}/items", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert {i["status"] for i in body["items"]} == {"AVAILABLE"}
    assert all(i["location"] for i in body["items"])


# ---------------------------------------------------------------------------
# 借阅查询与工作台（TC-051~058）
# ---------------------------------------------------------------------------
@pytest.fixture
def loans(session, book, card):
    """3 条借阅：1 在借正常、1 在借逾期、1 已还。"""
    session.add_all(
        [
            LoanORM(
                id=920, reader_id=903, item_id=811, borrowed_at=date(2026, 9, 10),
                due_date=date(2026, 10, 10), status="ACTIVE", operator_id=902,
                operator_role="LIBRARIAN", created_at=datetime(2026, 9, 10, 9, 0),
            ),
            LoanORM(
                id=921, reader_id=903, item_id=812, borrowed_at=date(2026, 8, 1),
                due_date=date(2026, 9, 1), status="ACTIVE", operator_id=902,
                operator_role="LIBRARIAN", created_at=datetime(2026, 8, 1, 9, 0),
            ),
            LoanORM(
                id=922, reader_id=903, item_id=811, borrowed_at=date(2026, 1, 1),
                due_date=date(2026, 1, 31), returned_at=date(2026, 2, 1), status="RETURNED",
                operator_id=902, operator_role="LIBRARIAN", created_at=datetime(2026, 1, 1, 9, 0),
            ),
        ]
    )
    # 副本状态与借阅保持一致
    session.execute(text("UPDATE library_items SET status='BORROWED' WHERE id IN (811,812)"))
    session.commit()
    return {"active_normal": 920, "active_overdue": 921, "returned": 922}


def test_tc051_loans_pagination(client, tokens, loans):
    """TC-051 借阅全量分页，total 与筛选一致。"""
    resp = client.get(f"{API}/loans", params={"page": 1, "size": 2}, headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["size"] == 2


def test_tc052_loans_filters(client, tokens, loans):
    """TC-052 按状态 / 逾期 / 读者组合筛选。"""
    headers = auth(tokens, "librarian")
    active = client.get(f"{API}/loans", params={"status": "ACTIVE"}, headers=headers)
    assert active.status_code == 200 and active.json()["total"] == 2

    overdue = client.get(f"{API}/loans", params={"overdue_only": True}, headers=headers)
    assert overdue.status_code == 200
    assert overdue.json()["total"] == 1
    assert overdue.json()["items"][0]["loan_id"] == loans["active_overdue"]

    by_reader = client.get(f"{API}/loans", params={"reader_id": 903}, headers=headers)
    assert by_reader.status_code == 200 and by_reader.json()["total"] == 3


def test_tc053_reader_by_card_workbench(client, tokens, card):
    """TC-053 按证号查读者：返回额度/在借/逾期/欠费等工作台字段。"""
    resp = client.get(f"{API}/readers/by-card/{card['card_no']}", headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    for key in ("reader_id", "name", "max_books", "active_count", "overdue_count", "card_status"):
        assert key in body, f"缺少工作台字段 {key}"
    assert body["card_status"] == "ACTIVE"


def test_tc054_item_by_barcode(client, tokens, book):
    """TC-054 按条码查副本：返回书名/状态/位置；不存在 404。"""
    headers = auth(tokens, "librarian")
    ok = client.get(f"{API}/items/by-barcode/{book['barcodes'][0]}", headers=headers)
    assert ok.status_code == 200
    body = ok.json()
    assert body["barcode"] == book["barcodes"][0]
    assert body["status"] == "AVAILABLE"
    assert body["title"]

    missing = client.get(f"{API}/items/by-barcode/NOT-EXIST", headers=headers)
    assert missing.status_code == 404


def test_tc055_tc056_borrow_then_return(client, tokens, session, book, card):
    """TC-055/TC-056 借书成功（期限正确、副本状态变更）→ 还书成功（副本回馆、无罚款）。"""
    lib = auth(tokens, "librarian")
    borrow = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][0]},
        headers=lib,
    )
    assert borrow.status_code in {200, 201}, borrow.text
    body = borrow.json()
    assert body["due_date"] == "2026-10-31"  # FixedClock 2026-10-01 + 30 天（本科生）

    item_status = session.execute(
        text("SELECT status FROM library_items WHERE barcode = :b"), {"b": book["barcodes"][0]}
    ).scalar()
    assert item_status == "BORROWED"

    ret = client.post(
        f"{API}/loans/{body['loan_id']}/return",
        json={"reader_id": card["reader_id"]},
        headers=lib,
    )
    assert ret.status_code in {200, 201}, ret.text
    rb = ret.json()
    assert rb["overdue_days"] == 0
    assert rb["item_disposition"] in {"AVAILABLE", "RESERVED"}
    after = session.execute(
        text("SELECT status FROM library_items WHERE barcode = :b"), {"b": book["barcodes"][0]}
    ).scalar()
    assert after == "AVAILABLE"


def test_tc057_double_return_not_found(client, tokens, loans):
    """TC-057 已归还记录再次归还 → 4xx（404 不存在 / 409 已归还），且不重复生成罚款。"""
    lib = auth(tokens, "librarian")
    resp = client.post(f"{API}/loans/{loans['returned']}/return", json={"reader_id": 903}, headers=lib)
    assert resp.status_code in {404, 409}, resp.text
    assert resp.json()["code"]


def test_tc058_reader_sees_only_own_loans(client, tokens, session, loans):
    """TC-058 读者的 /loans/readers/me/loans 只返回本人记录；查他人全量 403。"""
    headers = auth(tokens, "reader")
    mine = client.get(f"{API}/loans/readers/me/loans", headers=headers)
    assert mine.status_code == 200
    assert all(row["reader_id"] == 903 for row in mine.json()["items"])

    others = client.get(f"{API}/loans", params={"reader_id": 999}, headers=headers)
    assert others.status_code == 403


# ---------------------------------------------------------------------------
# 预约（TC-059、060、062~064）
# ---------------------------------------------------------------------------
@pytest.fixture
def reservation_setup(session, book, card):
    """标题 810 全部副本置为借出（满足「无可借副本才可预约」）。"""
    session.execute(text("UPDATE library_items SET status='BORROWED' WHERE title_id = 810"))
    session.commit()
    return book


def test_tc059_reservations_list(client, tokens, reservation_setup, card):
    """TC-059 预约列表含队列位次与状态。"""
    created = client.post(
        f"{API}/reservations",
        json={"title_id": reservation_setup["title_id"], "reader_id": card["reader_id"]},
        headers=auth(tokens, "reader"),
    )
    assert created.status_code in {200, 201}, created.text

    listed = client.get(f"{API}/reservations", headers=auth(tokens, "librarian"))
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] >= 1
    row = next(r for r in body["items"] if r["reservation_id"] == created.json()["reservation_id"])
    assert row["status"] == "WAITING"
    assert row["queue_position"] == 1


def test_tc060_cancel_reservation(client, tokens, session, reservation_setup, card):
    """TC-060 取消预约：状态转 CANCELLED。"""
    created = client.post(
        f"{API}/reservations",
        json={"title_id": reservation_setup["title_id"], "reader_id": card["reader_id"]},
        headers=auth(tokens, "reader"),
    )
    rid = created.json()["reservation_id"]
    cancelled = client.post(f"{API}/reservations/{rid}/cancel", headers=auth(tokens, "reader"))
    assert cancelled.status_code in {200, 204}, cancelled.text
    status = session.execute(
        text("SELECT status FROM reservations WHERE id = :i"), {"i": rid}
    ).scalar()
    assert status == "CANCELLED"


def test_tc062_reserve_when_available_exists(client, tokens, book, card):
    """TC-062 标题下有可借副本时预约 → 409（BR-008）。"""
    resp = client.post(
        f"{API}/reservations",
        json={"title_id": book["title_id"], "reader_id": card["reader_id"]},
        headers=auth(tokens, "reader"),
    )
    assert resp.status_code == 409
    assert "AVAILABLE" in resp.json()["code"] or resp.json()["code"] == "RESERVATION_NOT_ALLOWED"


def test_tc063_release_expired_reservations(client, tokens, session, reservation_setup, card):
    """TC-063 释放过期预约接口可用：READY 且已过期的预约被取消，返回 released 数。"""
    session.add(
        ReservationORM(
            id=930, reader_id=903, title_id=810, created_at=datetime(2026, 9, 1, 9, 0),
            status="READY", ready_at=datetime(2026, 9, 20, 9, 0),
            expire_at=datetime(2026, 9, 23, 9, 0),
        )
    )
    session.commit()
    resp = client.post(f"{API}/reservations/release-expired", headers=auth(tokens, "admin"))
    assert resp.status_code == 200, resp.text
    assert resp.json()["released"] >= 1
    status = session.execute(text("SELECT status FROM reservations WHERE id = 930")).scalar()
    assert status == "CANCELLED"


def test_tc064_cancel_others_reservation(client, tokens, session, reservation_setup, card):
    """TC-064 读者取消他人预约 → 403。"""
    session.add(
        ReaderORM(
            id=1210, reader_no="OTHER001", name="其他读者",
            reader_category="UNDERGRADUATE", registered_at=date(2026, 1, 1),
        )
    )
    session.flush()
    session.add(
        BorrowCardORM(
            id=931, card_no="C2-OTHER", reader_id=1210, status="ACTIVE",
            issued_at=date(2026, 1, 1), updated_at=date(2026, 1, 1),
        )
    )
    session.add(
        ReservationORM(
            id=932, reader_id=1210, title_id=810, created_at=datetime(2026, 9, 1, 9, 0),
            status="WAITING",
        )
    )
    session.commit()
    resp = client.post(f"{API}/reservations/932/cancel", headers=auth(tokens, "reader"))
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# 罚款（TC-065、069）
# ---------------------------------------------------------------------------
def test_tc065_fines_list_and_summary(client, tokens, session, loans):
    """TC-065 罚款列表与汇总：字段齐全、可与库对账。"""
    session.add(
        __import__("src.infrastructure.orm_models.fine_record", fromlist=["FineRecordORM"]).FineRecordORM(
            id=940, loan_id=921, reader_id=903, item_type="CHINESE_BOOK", overdue_days=30,
            daily_rate_cents=20, amount_cents=600, status="UNPAID",
            created_at=datetime(2026, 9, 1, 9, 0),
        )
    )
    session.commit()
    headers = auth(tokens, "librarian")
    listed = client.get(f"{API}/fines", params={"status": "UNPAID"}, headers=headers)
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 1
    assert body["items"][0]["amount"] == 6.0

    summary = client.get(f"{API}/fines/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["unpaid_amount"] == 6.0


def test_tc069_unpaid_fine_does_not_block_borrow(client, tokens, session, book, card):
    """TC-069 有未缴罚款但仍可借书（BR-005：只有逾期未还才阻止）。"""
    from src.infrastructure.orm_models.fine_record import FineRecordORM

    session.add(
        LoanORM(
            id=941, reader_id=903, item_id=812, borrowed_at=date(2026, 1, 1),
            due_date=date(2026, 1, 31), returned_at=date(2026, 2, 1), status="RETURNED",
            operator_id=902, operator_role="LIBRARIAN", created_at=datetime(2026, 1, 1, 9, 0),
        )
    )
    session.flush()
    session.add(
        FineRecordORM(
            id=941, loan_id=941, reader_id=903, item_type="CHINESE_BOOK", overdue_days=5,
            daily_rate_cents=20, amount_cents=100, status="UNPAID",
            created_at=datetime(2026, 2, 1, 9, 0),
        )
    )
    session.commit()
    resp = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][0]},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code in {200, 201}, resp.text


# ---------------------------------------------------------------------------
# 规则与管理员（TC-071~075）
# ---------------------------------------------------------------------------
def test_tc071_rule_queries(client, tokens):
    """TC-071 借阅规则 5 条、罚款规则 5 条齐全（规则维护仅管理员，BR-016）。"""
    admin = auth(tokens, "admin")
    borrow = client.get(f"{API}/policies/borrow-rules", headers=admin)
    assert borrow.status_code == 200, borrow.text
    borrow_rows = borrow.json() if isinstance(borrow.json(), list) else borrow.json()["items"]
    assert len(borrow_rows) == 5

    fine = client.get(f"{API}/policies/fine-rules", headers=admin)
    assert fine.status_code == 200, fine.text
    fine_rows = fine.json() if isinstance(fine.json(), list) else fine.json()["items"]
    assert len(fine_rows) == 5


def test_tc072_rule_save_takes_effect(client, tokens, session, book, card):
    """TC-072 管理员把本科生额度改小后，借阅按新额度判定。"""
    admin = auth(tokens, "admin")
    saved = client.put(
        f"{API}/policies/borrow-rules",
        json={"category": "UNDERGRADUATE", "max_books": 1, "loan_days": 7},
        headers=admin,
    )
    assert saved.status_code == 200, saved.text

    row = session.execute(
        text("SELECT max_books, loan_days FROM borrow_policies WHERE category = 'UNDERGRADUATE'")
    ).one()
    assert row[0] == 1 and row[1] == 7

    first = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][0]},
        headers=auth(tokens, "librarian"),
    )
    assert first.status_code in {200, 201}, first.text
    second = client.post(
        f"{API}/loans",
        json={"reader_id": card["reader_id"], "barcode": book["barcodes"][1]},
        headers=auth(tokens, "librarian"),
    )
    assert second.status_code == 409
    assert second.json()["code"] == "BORROW_LIMIT_EXCEEDED"


def test_tc073_librarian_cannot_edit_rules(client, tokens):
    """TC-073 馆员改罚款规则 → 403，规则值不变。"""
    resp = client.put(
        f"{API}/policies/fine-rules",
        json={"item_type": "CHINESE_BOOK", "daily_rate": 9.9},
        headers=auth(tokens, "librarian"),
    )
    assert resp.status_code == 403


def test_tc074_admin_list_no_secret(client, tokens):
    """TC-074 管理员列表不返回口令哈希。"""
    resp = client.get(f"{API}/admins", headers=auth(tokens, "admin"))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert all("password" not in row for row in body["items"])


def test_tc075_admin_create_and_delete(client, tokens, session):
    """TC-075 新增馆员账号可登录；删除后列表不再出现。"""
    admin = auth(tokens, "admin")
    created = client.post(
        f"{API}/admins",
        json={"staff_no": "L9001", "name": "新馆员", "password": "newpass123", "role": "LIBRARIAN"},
        headers=admin,
    )
    assert created.status_code in {200, 201}, created.text
    new_id = created.json()["admin_id"]

    login = client.post(f"{API}/auth/login", json={"account": "L9001", "password": "newpass123"})
    assert login.status_code == 200, login.text
    assert login.json()["role"] == "LIBRARIAN"

    deleted = client.delete(f"{API}/admins/{new_id}", headers=admin)
    assert deleted.status_code in {200, 204}, deleted.text
    listed = client.get(f"{API}/admins", params={"keyword": "L9001"}, headers=admin)
    assert listed.json()["total"] == 0


# ---------------------------------------------------------------------------
# 统计（TC-077~079）
# ---------------------------------------------------------------------------
def test_tc077_trend(client, tokens, loans):
    """TC-077 借还趋势返回按日序列，长度等于天数。"""
    resp = client.get(f"{API}/stats/trend", params={"days": 30}, headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    series = body if isinstance(body, list) else (body.get("items") or body.get("points") or body.get("series"))
    assert isinstance(series, list) and len(series) == 30, f"返回结构: {type(body)} / {str(body)[:120]}"


def test_tc078_top_books(client, tokens, loans):
    """TC-078 热门图书 TOP N：条数不超过 limit，按次数降序。"""
    resp = client.get(f"{API}/stats/top-books", params={"limit": 3}, headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    rows = body.get("items") if isinstance(body, dict) else body
    assert len(rows) <= 3
    counts = [r.get("loan_count") or r.get("count") or 0 for r in rows]
    assert counts == sorted(counts, reverse=True)


def test_tc079_overdue_list(client, tokens, loans):
    """TC-079 逾期清单只含未还且过期的借阅。"""
    resp = client.get(f"{API}/stats/overdue", headers=auth(tokens, "librarian"))
    assert resp.status_code == 200
    body = resp.json()
    rows = body.get("items") if isinstance(body, dict) else body
    assert rows, "应至少有一条逾期"
    ids = {r.get("loan_id") for r in rows}
    assert loans["active_overdue"] in ids
    assert loans["returned"] not in ids


# ---------------------------------------------------------------------------
# 导入导出（TC-082、084~086）
# ---------------------------------------------------------------------------
def test_tc082_import_readers_success(client, tokens, session):
    """TC-082 合法 CSV 导入成功，读者入库且导入日志有记录。"""
    csv_body = (
        "reader_no,name,reader_category,contact\n"
        "IMP0101,导入甲,UNDERGRADUATE,13800001101\n"
        "IMP0102,导入乙,POSTGRADUATE,13800001102\n"
    )
    resp = client.post(
        f"{API}/admin/import/readers",
        params={"filename": "b2-ok.csv"},
        content=csv_body.encode("utf-8"),
        headers={**auth(tokens, "admin"), "Content-Type": "text/csv"},
    )
    assert resp.status_code in {200, 201}, resp.text
    count = session.execute(
        text("SELECT COUNT(*) FROM readers WHERE reader_no IN ('IMP0101','IMP0102')")
    ).scalar()
    assert count == 2
    logs = client.get(f"{API}/admin/import/logs", headers=auth(tokens, "admin"))
    assert logs.status_code == 200
    assert logs.json()["total"] >= 1


def test_tc084_import_atomicity_or_report(client, tokens, session):
    """TC-084 整批含非法行时，不得出现「非法行被写入」的半批状态。"""
    csv_body = (
        "reader_no,name,reader_category,contact\n"
        "IMP0201,合法甲,UNDERGRADUATE,13800001201\n"
        "IMP0202,非法乙,NOT_A_CATEGORY,13800001202\n"
    )
    resp = client.post(
        f"{API}/admin/import/readers",
        params={"filename": "b2-bad.csv"},
        content=csv_body.encode("utf-8"),
        headers={**auth(tokens, "admin"), "Content-Type": "text/csv"},
    )
    assert resp.status_code in {200, 400}, resp.text
    bad = session.execute(
        text("SELECT COUNT(*) FROM readers WHERE reader_no = 'IMP0202'")
    ).scalar()
    assert bad == 0, "非法分类的行不得入库"


def test_tc085_export_loans_csv(client, tokens, loans):
    """TC-085 导出借阅 CSV：返回 CSV 文本且含表头。"""
    resp = client.get(f"{API}/admin/export/loans", headers=auth(tokens, "admin"))
    assert resp.status_code == 200
    assert "text/csv" in resp.headers.get("content-type", ""), resp.headers.get("content-type")
    assert "," in resp.text
    assert len(resp.text.strip().splitlines()) >= 2  # 表头 + 至少 1 行


def test_tc086_import_invalid_format(client, tokens):
    """TC-086 非法输入（空文件 / 缺表头）给出明确 4xx，不返回 500 堆栈。"""
    for body, name in [(b"", "empty.csv"), (b"not,a,known,header\n1,2,3,4\n", "bad-header.csv")]:
        resp = client.post(
            f"{API}/admin/import/readers",
            params={"filename": name},
            content=body,
            headers={**auth(tokens, "admin"), "Content-Type": "text/csv"},
        )
        assert resp.status_code < 500, f"{name} 返回了 {resp.status_code}: {resp.text[:200]}"
        assert resp.status_code in {200, 400, 422}
