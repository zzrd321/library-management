"""业务唯一性测试（T09：MySQL 生成列语义）。

SQLite 时代靠部分索引（``WHERE status = 'ACTIVE'``）；MySQL 改为生成列 +
唯一索引。断言的行为完全一致：
- 同一读者两张 ACTIVE 借阅证 / 同一副本两条 ACTIVE 借阅 / 同一读者同一标题
  两条 WAITING 预约 → IntegrityError；
- 「先 CANCELLED / RETURNED 再插入 ACTIVE / WAITING」放行（注销重办、还后再借、
  取消再约）。
父行由 tests/conftest.py 的 ``parents`` 自动预置（外键要求）。
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from sqlalchemy.exc import IntegrityError

from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reservation import ReservationORM

CARD_BASE = dict(issued_at=date(2026, 1, 1), updated_at=date(2026, 1, 1))
LOAN_BASE = dict(
    borrowed_at=date(2026, 1, 1),
    due_date=date(2026, 1, 10),
    operator_id=1,
    operator_role="LIBRARIAN",
    created_at=datetime(2026, 1, 1, 9, 0),
)


def test_cards_block_two_active_same_reader(session):
    session.add_all(
        [
            BorrowCardORM(card_no="C1", reader_id=1, status="ACTIVE", **CARD_BASE),
            BorrowCardORM(card_no="C2", reader_id=1, status="ACTIVE", **CARD_BASE),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_cards_allow_active_after_cancelled(session):
    session.add_all(
        [
            BorrowCardORM(card_no="C3", reader_id=2, status="CANCELLED", **CARD_BASE),
            BorrowCardORM(card_no="C4", reader_id=2, status="ACTIVE", **CARD_BASE),
        ]
    )
    session.flush()  # 不应抛错


def test_loans_block_two_active_same_item(session):
    session.add_all(
        [
            LoanORM(item_id=3, reader_id=1, status="ACTIVE", **LOAN_BASE),
            LoanORM(item_id=3, reader_id=1, status="ACTIVE", **LOAN_BASE),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_loans_allow_active_after_returned(session):
    session.add_all(
        [
            LoanORM(
                item_id=4,
                reader_id=1,
                status="RETURNED",
                returned_at=date(2026, 1, 20),
                **LOAN_BASE,
            ),
            LoanORM(item_id=4, reader_id=1, status="ACTIVE", **LOAN_BASE),
        ]
    )
    session.flush()  # 不应抛错


def test_reservations_block_two_waiting_same_pair(session):
    created = datetime(2026, 1, 1, 9, 0)
    session.add_all(
        [
            ReservationORM(reader_id=1, title_id=1, status="WAITING", created_at=created),
            ReservationORM(reader_id=1, title_id=1, status="WAITING", created_at=created),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_reservations_allow_waiting_after_cancelled(session):
    created = datetime(2026, 1, 1, 9, 0)
    session.add_all(
        [
            ReservationORM(reader_id=2, title_id=2, status="CANCELLED", created_at=created),
            ReservationORM(reader_id=2, title_id=2, status="WAITING", created_at=created),
        ]
    )
    session.flush()  # 不应抛错
