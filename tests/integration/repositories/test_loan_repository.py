"""LoanRepository 集成测试。

覆盖：save + get_by_id、find_active_by_reader / find_overdue_by_reader、
同一副本两条 ACTIVE Loan → IntegrityError（uq_loans_active_item 部分唯一索引）。
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from src.domain.common.enums import LoanStatus, Role
from src.domain.model import Loan
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import LoanRepositoryImpl


def _make_loan(item_id: int, due_date: date, reader_id: int = 1) -> Loan:
    return Loan(
        id=None,
        reader_id=reader_id,
        item_id=item_id,
        borrowed_at=date(2026, 9, 1),
        due_date=due_date,
        returned_at=None,
        operator_id=99,
        operator_role=Role.LIBRARIAN,
    )


def test_save_and_get_by_id(session):
    repo = LoanRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    loan = repo.save(_make_loan(item_id=1, due_date=date(2026, 10, 1)))

    assert loan.id is not None
    fetched = repo.get_by_id(loan.id)
    assert fetched is not None
    assert fetched.item_id == 1
    assert fetched.status == LoanStatus.ACTIVE


def test_find_active_and_overdue_by_reader(session):
    repo = LoanRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_loan(item_id=2, due_date=date(2026, 9, 10), reader_id=5))
    repo.save(_make_loan(item_id=3, due_date=date(2026, 12, 1), reader_id=5))

    active = repo.find_active_by_reader(5)
    assert len(active) == 2

    # 以 2026-09-15 为"今天"：仅 due_date=2026-09-10 的那条逾期。
    overdue = repo.find_overdue_by_reader(5, date(2026, 9, 15))
    assert len(overdue) == 1
    assert overdue[0].item_id == 2

    # 以 2026-09-09 为"今天"：无逾期。
    assert repo.find_overdue_by_reader(5, date(2026, 9, 9)) == []


def test_two_active_loans_same_item_raises(session):
    repo = LoanRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_loan(item_id=4, due_date=date(2026, 10, 1)))

    with pytest.raises(IntegrityError):
        repo.save(_make_loan(item_id=4, due_date=date(2026, 10, 2)))
    session.rollback()
