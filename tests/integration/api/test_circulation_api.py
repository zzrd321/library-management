"""借阅流通 API 集成测试（UC-011 / FR-011）。

依据：specs/15-test-plan.md TC-003~007、TC-016；specs/14-api-spec.md §2.4。
覆盖借书成功、证无效、超额、超期、不可借、副本不存在、角色越权、缺参、并发借同一副本。
并发用例使用独立文件库 fixture（非 :memory:，配合 WAL + 每请求新建 session）。
"""

from __future__ import annotations

import os
import tempfile
import threading
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session as DBSession, sessionmaker

from src.api.dependencies import get_clock, get_session
from src.domain.common.enums import CardStatus, Role
from src.domain.model import Loan
from src.infrastructure import orm_models  # noqa: F401  注册全部表
from src.infrastructure.clock import FixedClock
from src.infrastructure.db import Base, create_engine_and_session
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reservation import ReservationORM
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.seed import seed_database
from src.main import app


# ---------- 辅助：通过 API 准备读者/证/标题/副本 ----------

def _create_reader(client: TestClient, reader_no: str) -> int:
    r = client.post(
        "/api/v1/readers",
        json={"name": "读者", "reader_category": "UNDERGRADUATE", "reader_no": reader_no},
    )
    assert r.status_code == 201, r.text
    rid = r.json()["reader_id"]
    c = client.post("/api/v1/cards", json={"reader_id": rid}, headers={"X-Admin-Id": "1"})
    assert c.status_code == 201
    return rid


def _create_item(client: TestClient, barcode: str, item_type: str = "CHINESE_BOOK") -> int:
    t = client.post(
        "/api/v1/titles",
        json={
            "title": "算法导论",
            "authors": "Cormen",
            "isbn": "9780262033848",
            "publisher": "MIT",
            "category_code": "TP",
            "item_type": item_type,
        },
        headers={"X-Librarian-Id": "1"},
    )
    assert t.status_code == 201, t.text
    tid = t.json()["title_id"]
    i = client.post(
        f"/api/v1/titles/{tid}/items",
        json={"barcode": barcode, "location": "A-1", "item_type": item_type},
        headers={"X-Librarian-Id": "1"},
    )
    assert i.status_code == 201, i.text
    return tid


def _borrow(client: TestClient, reader_id: int, barcode: str) -> TestClient:
    return client.post(
        "/api/v1/loans",
        json={"reader_id": reader_id, "barcode": barcode},
        headers={"X-Librarian-Id": "1"},
    )


def _item_id(session, barcode: str) -> int:
    """按条码取真实副本 id（MySQL 外键要求借阅记录的 item_id 必须存在）。"""
    return session.query(LibraryItemORM).filter_by(barcode=barcode).one().id


# ---------- 业务用例 ----------

def test_borrow_success(client: TestClient):
    rid = _create_reader(client, "R-SUCCESS")
    _create_item(client, "BC001")
    resp = _borrow(client, rid, "BC001")
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["loan_id"] > 0
    assert data["item_barcode"] == "BC001"
    assert data["operator_id"] == 1
    # 本科生 30 天（BR-002）
    assert data["due_date"] == (date(2026, 10, 1) + timedelta(days=30)).isoformat()


def test_borrow_card_not_active(client: TestClient, session):
    rid = _create_reader(client, "R-FROZEN")
    _create_item(client, "BC001")
    card_repo = BorrowCardRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    card = card_repo.find_active_by_reader(rid)
    card.freeze()
    card_repo.save(card)
    session.commit()

    resp = _borrow(client, rid, "BC001")
    assert resp.status_code == 409
    assert resp.json()["code"] == "CARD_NOT_ACTIVE"


def test_borrow_limit_exceeded(client: TestClient, session):
    rid = _create_reader(client, "R-LIMIT")
    _create_item(client, "BC001")
    loan_repo = LoanRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    for n in range(5):
        barcode = f"BC-L{n}"
        _create_item(client, barcode)
        loan = Loan(
            id=None,
            reader_id=rid,
            item_id=_item_id(session, barcode),
            borrowed_at=date(2026, 10, 1),
            due_date=date(2026, 11, 1),
            returned_at=None,
            operator_id=1,
            operator_role=Role.LIBRARIAN,
        )
        loan_repo.save(loan)
    session.commit()

    resp = _borrow(client, rid, "BC001")
    assert resp.status_code == 409
    body = resp.json()
    assert body["code"] == "BORROW_LIMIT_EXCEEDED"
    assert body["details"]["current"] == 5
    assert body["details"]["limit"] == 5


def test_borrow_overdue(client: TestClient, session):
    rid = _create_reader(client, "R-OVERDUE")
    _create_item(client, "BC001")
    _create_item(client, "BC-OVD")
    loan_repo = LoanRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    loan = Loan(
        id=None,
        reader_id=rid,
        item_id=_item_id(session, "BC-OVD"),
        borrowed_at=date(2026, 9, 1),
        due_date=date(2026, 9, 20),
        returned_at=None,
        operator_id=1,
        operator_role=Role.LIBRARIAN,
    )
    loan_repo.save(loan)
    session.commit()

    resp = _borrow(client, rid, "BC001")
    assert resp.status_code == 409
    assert resp.json()["code"] == "OVERDUE_LOAN_EXISTS"


def test_borrow_item_not_available(client: TestClient):
    rid_a = _create_reader(client, "RA")
    _create_item(client, "BC001")
    assert _borrow(client, rid_a, "BC001").status_code == 201
    # 另一读者再借同一副本 → 已被借出
    rid_b = _create_reader(client, "RB")
    resp = _borrow(client, rid_b, "BC001")
    assert resp.status_code == 409
    assert resp.json()["code"] == "ITEM_NOT_AVAILABLE"


def test_borrow_item_not_found(client: TestClient):
    rid = _create_reader(client, "RA")
    resp = _borrow(client, rid, "NOPE")
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_borrow_as_reader_forbidden(client: TestClient):
    rid = _create_reader(client, "RA")
    _create_item(client, "BC001")
    resp = client.post(
        "/api/v1/loans",
        json={"reader_id": rid, "barcode": "BC001"},
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 403


def test_borrow_missing_reader_id(client: TestClient):
    resp = client.post(
        "/api/v1/loans",
        json={"barcode": "BC001"},
        headers={"X-Librarian-Id": "1"},
    )
    # 缺 reader_id → 请求校验失败 → 400 VALIDATION_FAILED（T10 契约）
    assert resp.status_code == 400
    assert resp.json()["code"] == "VALIDATION_FAILED"


# ---------- 还书用例（UC-012 / FR-012；TC-008~010、TC-017、BR-012） ----------

def _make_overdue_loan(session, barcode: str, reader_id: int, due_date: date) -> int:
    """方式 A：直接落一条 ACTIVE Loan（due_date < today），并同步将副本置 BORROWED，
    使 return_book 内 item.mark_available() 的前置状态合法（归还时 item 为 BORROWED）。"""
    from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl

    clock = FixedClock(date(2026, 10, 1))
    item_repo = LibraryItemRepositoryImpl(session, clock)
    item = item_repo.get_by_barcode(barcode)
    loan_repo = LoanRepositoryImpl(session, clock)
    loan = Loan(
        id=None,
        reader_id=reader_id,
        item_id=item.id,
        borrowed_at=date(2026, 9, 1),
        due_date=due_date,
        returned_at=None,
        operator_id=1,
        operator_role=Role.LIBRARIAN,
    )
    saved_loan = loan_repo.save(loan)
    item.mark_borrowed()
    item_repo.save(item)
    session.commit()
    return saved_loan.id


def test_return_success_no_fine(client):
    rid = _create_reader(client, "R-RET-OK")
    _create_item(client, "BC201")
    loan_id = _borrow(client, rid, "BC201").json()["loan_id"]
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["overdue_days"] == 0
    assert data["fine_amount"] == 0.0
    assert data["fine_status"] is None
    assert data["item_disposition"] == "AVAILABLE"


def test_return_overdue_generates_fine(client, session):
    rid = _create_reader(client, "R-RET-OVD")
    _create_item(client, "BC202")
    loan_id = _make_overdue_loan(session, "BC202", rid, date(2026, 9, 20))
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["overdue_days"] == 11  # (2026-10-01 - 2026-09-20)
    assert data["fine_amount"] == 2.20  # 11 天 * 0.20 元/天
    assert data["fine_status"] == "UNPAID"
    assert data["item_disposition"] == "AVAILABLE"


def test_return_overdue_capped(client, session):
    rid = _create_reader(client, "R-RET-CAP")
    _create_item(client, "BC203")
    loan_id = _make_overdue_loan(
        session, "BC203", rid, date(2026, 10, 1) - timedelta(days=400)
    )
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["fine_amount"] == 50.00  # BR-004 封顶 50.00


def test_return_duplicate_rejected(client):
    rid = _create_reader(client, "R-RET-DUP")
    _create_item(client, "BC204")
    loan_id = _borrow(client, rid, "BC204").json()["loan_id"]
    first = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert second.status_code == 409
    assert second.json()["code"] == "LOAN_ALREADY_RETURNED"


def test_return_loan_not_found(client):
    r = client.post(
        "/api/v1/loans/999999/return",
        json={"reader_id": 1},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"


def test_return_as_reader_forbidden(client):
    rid = _create_reader(client, "R-RET-RD")
    _create_item(client, "BC205")
    loan_id = _borrow(client, rid, "BC205").json()["loan_id"]
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-User-Id": "1"},
    )
    assert r.status_code == 403


def test_return_allocates_to_waiting_reservation(client, session):
    rid_a = _create_reader(client, "R-RET-A")
    rid_b = _create_reader(client, "R-RET-B")
    tid = _create_item(client, "BC206")
    loan_id = _borrow(client, rid_a, "BC206").json()["loan_id"]
    # 造一条有效预约（标题下无 AVAILABLE 副本，因刚借出）
    resv = client.post(
        "/api/v1/reservations",
        json={"title_id": tid, "reader_id": rid_b},
        headers={"X-User-Id": str(rid_b)},
    )
    assert resv.status_code == 201, resv.text
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid_a},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["item_disposition"] == f"RESERVED_TO:{rid_b}"
    # DB 中该预约变 READY（BR-009/010 FIFO 到书分配）
    orm = session.query(ReservationORM).filter_by(reader_id=rid_b, title_id=tid).one()
    assert orm.status == "READY"


def test_return_succeeds_when_card_frozen(client, session):
    # BR-012 / UC-012 备选流 3a：借阅证冻结仍允许归还
    rid = _create_reader(client, "R-RET-FRZ")
    _create_item(client, "BC207")
    loan_id = _borrow(client, rid, "BC207").json()["loan_id"]
    card_repo = BorrowCardRepositoryImpl(session, FixedClock(date(2026, 10, 1)))
    card = card_repo.find_active_by_reader(rid)
    card.freeze()
    card_repo.save(card)
    session.commit()
    r = client.post(
        f"/api/v1/loans/{loan_id}/return",
        json={"reader_id": rid},
        headers={"X-Librarian-Id": "1"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["item_disposition"] == "AVAILABLE"


# ---------- 并发用例（TC-016）：独立文件库 + 多线程 ----------

@pytest.fixture
def file_engine():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine, _ = create_engine_and_session(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
    try:
        os.remove(path)
    except OSError:
        pass


@pytest.fixture
def file_client(file_engine):
    SessionLocal = sessionmaker(bind=file_engine, autoflush=False, future=True)
    seed_database(file_engine)

    def _override_session():
        sess = SessionLocal()
        try:
            yield sess
        finally:
            sess.close()

    def _override_clock():
        return FixedClock(date(2026, 10, 1))

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_clock] = _override_clock
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_concurrent_borrow_same_item(file_client, file_engine, monkeypatch):
    # 说明：Starlette TestClient 的 portal 会串行化 HTTP 请求，无法真正并发复现
    # BR-015 的状态条件更新竞争（一个请求提交后另一个才加载副本，会返回 ITEM_NOT_AVAILABLE）。
    # 因此此处用两个线程直接调用 CirculationService（各自独立 session，落在同一文件库），
    # 并用 monkeypatch + Barrier 让两线程都到达 try_mark_borrowed 的状态条件更新点后再同时
    # 放行，从而确定性触发并发冲突（CONCURRENCY_CONFLICT）：先提交的 UPDATE 命中 1 行，
    # 后提交的 UPDATE（WHERE status='AVAILABLE'）命中 0 行。
    from src.application.circulation_service import CirculationService
    from src.domain.common.errors import ConcurrencyConflictError

    rid_a = _create_reader(file_client, "RA")
    rid_b = _create_reader(file_client, "RB")
    _create_item(file_client, "BC001")

    SessionLocal = sessionmaker(bind=file_engine, autoflush=False, future=True)
    clock = FixedClock(date(2026, 10, 1))

    barrier = threading.Barrier(2)
    original = LibraryItemRepositoryImpl.try_mark_borrowed

    def patched_try_mark_borrowed(self, item_id, expected_version=None):
        barrier.wait(timeout=10)  # 两线程都到达状态条件更新点再放行
        return original(self, item_id, expected_version)

    monkeypatch.setattr(
        LibraryItemRepositoryImpl, "try_mark_borrowed", patched_try_mark_borrowed
    )

    def _borrow_svc(rid):
        s = SessionLocal()
        try:
            svc = CirculationService(s, clock)
            return svc.borrow_book(
                operator_id=1, operator_role=Role.LIBRARIAN, reader_id=rid, barcode="BC001"
            )
        finally:
            s.close()

    results: dict[str, object] = {}

    def _t_a() -> None:
        try:
            results["a"] = _borrow_svc(rid_a)
        except Exception as e:  # noqa: BLE001
            results["a"] = e

    def _t_b() -> None:
        try:
            results["b"] = _borrow_svc(rid_b)
        except Exception as e:  # noqa: BLE001
            results["b"] = e

    t1 = threading.Thread(target=_t_a)
    t2 = threading.Thread(target=_t_b)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    ok = [r for r in (results["a"], results["b"]) if isinstance(r, Loan)]
    errs = [r for r in (results["a"], results["b"]) if isinstance(r, Exception)]
    assert len(ok) == 1, (ok, errs)
    assert len(errs) == 1, (ok, errs)
    assert isinstance(errs[0], ConcurrencyConflictError)

    # DB 中该副本最多一条 ACTIVE Loan
    item_repo = LibraryItemRepositoryImpl(DBSession(file_engine), clock)
    item = item_repo.get_by_barcode("BC001")
    with DBSession(file_engine) as s:
        active = s.query(LoanORM).filter_by(item_id=item.id, status="ACTIVE").count()
    assert active == 1
