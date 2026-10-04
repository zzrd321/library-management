"""3 条部分唯一索引的并发安全测试（BR-001 / BR-015 / BR-011）。

验证：同一读者两张 ACTIVE 借阅证 / 同一副本两条 ACTIVE 借阅记录 / 同一读者同一标题
两条 WAITING 预约，均触发 IntegrityError；而「先 CANCELLED/RETURNED 再插入 ACTIVE/
WAITING」放行（业务允许注销后重办、还书后可再借、取消后可再约）。
"""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError

from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reservation import ReservationORM


def test_cards_block_two_active_same_reader(session):
    session.add_all(
        [
            BorrowCardORM(card_no="C1", reader_id=1, issued_at="2026-01-01", updated_at="2026-01-01", status="ACTIVE"),
            BorrowCardORM(card_no="C2", reader_id=1, issued_at="2026-01-01", updated_at="2026-01-01", status="ACTIVE"),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_cards_allow_active_after_cancelled(session):
    session.add_all(
        [
            BorrowCardORM(card_no="C3", reader_id=2, issued_at="2026-01-01", updated_at="2026-01-01", status="CANCELLED"),
            BorrowCardORM(card_no="C4", reader_id=2, issued_at="2026-01-01", updated_at="2026-01-01", status="ACTIVE"),
        ]
    )
    session.flush()  # 不应抛错


def test_loans_block_two_active_same_item(session):
    base = dict(reader_id=1, borrowed_at="2026-01-01", due_date="2026-01-10", operator_id=1, created_at="2026-01-01T00:00:00")
    session.add_all(
        [
            LoanORM(item_id=1, status="ACTIVE", **base),
            LoanORM(item_id=1, status="ACTIVE", **base),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_loans_allow_active_after_returned(session):
    base = dict(reader_id=1, borrowed_at="2026-01-01", due_date="2026-01-10", operator_id=1, created_at="2026-01-01T00:00:00")
    session.add_all(
        [
            LoanORM(item_id=2, status="RETURNED", **base),
            LoanORM(item_id=2, status="ACTIVE", **base),
        ]
    )
    session.flush()  # 不应抛错


def test_reservations_block_two_waiting_same_pair(session):
    base = dict(created_at="2026-01-01T00:00:00")
    session.add_all(
        [
            ReservationORM(reader_id=1, title_id=1, status="WAITING", **base),
            ReservationORM(reader_id=1, title_id=1, status="WAITING", **base),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_reservations_allow_waiting_after_cancelled(session):
    base = dict(created_at="2026-01-01T00:00:00")
    session.add_all(
        [
            ReservationORM(reader_id=2, title_id=2, status="CANCELLED", **base),
            ReservationORM(reader_id=2, title_id=2, status="WAITING", **base),
        ]
    )
    session.flush()  # 不应抛错
