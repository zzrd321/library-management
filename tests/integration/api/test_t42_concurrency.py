"""T42 并发与一致性验收测试（E 独立编写）。

验证目标（对应 `docs/qa/02-测试用例表.md` TC-098～TC-100）：
1. 同一副本被 10 个读者并发借阅 → **恰好 1 个成功**，其余明确失败，库中最多 1 条在借（BR-015）；
2. 同一读者并发重复提交同一副本 → 只产生 1 条借阅，在借数只 +1；
3. 同一标题 3 个读者并发预约 → 全部入队且队列位次唯一递增（BR-009）。

实现要点：并发只能用**真实数据库连接**，因此这里不用 ``client`` fixture（它注入的是单个共享
Session，不是线程安全的），而是把 ``get_session`` 覆盖成「每请求新建 Session」。

运行：``pytest tests/integration/api/test_t42_concurrency.py -q``
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_clock, get_session
from src.infrastructure.clock import FixedClock
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.seed import seed_database
from src.main import app

API = "/api/v1"
LIB_HEADERS = {"X-Librarian-Id": "1"}  # 测试环境兼容通道，避免为并发场景签发 10 个 token


@pytest.fixture
def concurrent_env(engine, seed):
    """把 get_session 覆盖为「每请求新 Session」，使多线程各自持有独立连接。"""
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    def _session_per_request():
        sess = SessionLocal()
        try:
            yield sess
        finally:
            sess.close()

    app.dependency_overrides[get_session] = _session_per_request
    app.dependency_overrides[get_clock] = lambda: FixedClock(date(2026, 10, 1))
    yield engine
    app.dependency_overrides.clear()


@pytest.fixture
def borrow_setup(engine):
    """1 个标题 + 1 个可借副本 + N 个持有效证且额度充足的读者。"""
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    sess = SessionLocal()
    try:
        from src.infrastructure.orm_models.book_title import BookTitleORM

        sess.add(
            BookTitleORM(
                id=700,
                title="并发测试书目",
                authors="并发作者",
                item_type="CHINESE_BOOK",
                created_at=datetime(2026, 1, 1, 8, 0),
            )
        )
        sess.add(
            LibraryItemORM(
                id=700,
                barcode="CONC-B0001",
                title_id=700,
                item_type="CHINESE_BOOK",
                status="AVAILABLE",
            )
        )
        for i in range(1, 11):
            sess.add(
                ReaderORM(
                    id=700 + i,
                    reader_no=f"CONC{i:04d}",
                    name=f"并发读者{i}",
                    reader_category="DOCTORAL",  # 额度 15，10 并发不会撞额度
                    registered_at=date(2026, 1, 1),
                )
            )
        # 先落读者再落借阅证：ORM 未声明 relationship，SQLAlchemy 无法自动推断插入顺序
        sess.flush()
        for i in range(1, 11):
            sess.add(
                BorrowCardORM(
                    id=700 + i,
                    card_no=f"CONC-C{i:04d}",
                    reader_id=700 + i,
                    status="ACTIVE",
                    issued_at=date(2026, 1, 1),
                    updated_at=date(2026, 1, 1),
                )
            )
        sess.commit()
    finally:
        sess.close()
    return {"item_id": 700, "barcode": "CONC-B0001", "reader_ids": list(range(701, 711))}


def _post_borrow(reader_id: int, barcode: str) -> int:
    """在线程内新建自己的 TestClient，返回状态码。"""
    with TestClient(app) as client:
        resp = client.post(
            f"{API}/loans",
            json={"reader_id": reader_id, "barcode": barcode},
            headers=LIB_HEADERS,
        )
        return resp.status_code


def test_tc098_same_item_ten_concurrent_borrows(concurrent_env, borrow_setup):
    """TC-098 10 个读者并发借同一副本：恰好 1 个 201，其余 409，库中仅 1 条在借。"""
    barcode = borrow_setup["barcode"]
    reader_ids = borrow_setup["reader_ids"]

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(_post_borrow, rid, barcode) for rid in reader_ids]
        statuses = [f.result() for f in futures]

    assert statuses.count(201) == 1, f"应恰好 1 个成功，实际状态码={statuses}"
    assert statuses.count(409) == 9, f"其余应全部 409，实际状态码={statuses}"

    SessionLocal = sessionmaker(bind=concurrent_env, future=True)
    sess = SessionLocal()
    try:
        active = sess.execute(
            text("SELECT COUNT(*) FROM loans WHERE item_id = 700 AND status = 'ACTIVE'")
        ).scalar()
        item_status = sess.execute(
            text("SELECT status FROM library_items WHERE id = 700")
        ).scalar()
    finally:
        sess.close()

    assert active == 1, f"同一副本最多 1 条在借记录，实际 {active}"
    assert item_status == "BORROWED"


def test_tc099_same_reader_concurrent_submits(concurrent_env, borrow_setup):
    """TC-099 同一读者 5 次并发提交同一副本：只成交 1 笔，其余明确失败。"""
    barcode = borrow_setup["barcode"]
    reader_id = borrow_setup["reader_ids"][0]

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(_post_borrow, reader_id, barcode) for _ in range(5)]
        statuses = [f.result() for f in futures]

    assert statuses.count(201) == 1, f"应恰好 1 个成功，实际状态码={statuses}"
    assert all(code in {201, 409} for code in statuses), f"不允许 5xx：{statuses}"

    SessionLocal = sessionmaker(bind=concurrent_env, future=True)
    sess = SessionLocal()
    try:
        loans = sess.execute(
            text("SELECT COUNT(*) FROM loans WHERE reader_id = :r AND item_id = 700"),
            {"r": reader_id},
        ).scalar()
    finally:
        sess.close()
    assert loans == 1


def test_tc100_concurrent_reservations_get_unique_positions(concurrent_env, borrow_setup):
    """TC-100 3 个读者并发预约同一标题：全部入队，队列位次 1/2/3 唯一。"""
    # 标题 700 下唯一副本置为已借出，满足「无可借副本才可预约」（BR-008）
    SessionLocal = sessionmaker(bind=concurrent_env, future=True)
    sess = SessionLocal()
    try:
        sess.execute(text("UPDATE library_items SET status = 'BORROWED' WHERE id = 700"))
        sess.commit()
    finally:
        sess.close()

    def _reserve(reader_id: int):
        with TestClient(app) as client:
            resp = client.post(
                f"{API}/reservations",
                json={"title_id": 700, "reader_id": reader_id},
                headers={"X-User-Id": str(reader_id)},
            )
            return resp.status_code, resp.json()

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(_reserve, rid) for rid in (701, 702, 703)]
        results = [f.result() for f in futures]

    ok = [body for code, body in results if code in {200, 201}]
    assert len(ok) == 3, f"3 个不同读者都应成功，实际={[(c, b.get('code')) for c, b in results]}"
    positions = sorted(body["queue_position"] for body in ok)
    assert positions == [1, 2, 3], f"队列位次应唯一递增，实际 {positions}"
