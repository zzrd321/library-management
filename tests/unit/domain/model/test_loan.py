"""Loan 聚合根单测（BR-002、BR-017、FR-011）。"""

from __future__ import annotations

from datetime import date

import pytest

from src.domain.common.enums import Language, LoanStatus, ReaderCategory, Role
from src.domain.common.errors import ValidationError
from src.domain.model.library_item import Book
from src.domain.model.loan import Loan
from src.domain.model.reader import StudentReader


class _StubPolicy:
    """T-04 BorrowPolicy 的最小兼容桩：暴露 loan_days: int。"""

    def __init__(self, loan_days: int) -> None:
        self.loan_days = loan_days


def _reader() -> StudentReader:
    return StudentReader(
        id=1, name="张三", category=ReaderCategory.UNDERGRADUATE,
        reader_number="20210001", contact="138", registered_at=date(2026, 1, 1),
    )


def _item() -> Book:
    return Book(id=1, barcode="B001", location="A1", title_id=1, language=Language.CHINESE)


def test_create_computes_due_date_for_undergraduate_30_days() -> None:
    loan = Loan.create(
        _reader(), _item(), _StubPolicy(loan_days=30),
        today=date(2026, 1, 1), operator_id=9, operator_role=Role.LIBRARIAN,
    )
    assert loan.id is None  # id 由 T-03 Repository 分配
    assert loan.due_date == date(2026, 1, 31)  # 自然日 30 天
    assert loan.status == LoanStatus.ACTIVE
    assert loan.reader_id == 1
    assert loan.item_id == 1


def test_overdue_days_natural_days() -> None:
    loan = Loan(
        id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 1),
        due_date=date(2026, 1, 10), returned_at=None, operator_id=9,
        operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE,
    )
    assert loan.overdue_days(date(2026, 1, 15)) == 5
    assert loan.overdue_days(date(2026, 1, 8)) == 0  # 未超期记 0
    assert loan.is_overdue(date(2026, 1, 11)) is True
    assert loan.is_overdue(date(2026, 1, 10)) is False  # 临界日不计


def test_return_item_sets_returned_and_rejects_duplicate() -> None:
    loan = Loan(
        id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 1),
        due_date=date(2026, 1, 10), returned_at=None, operator_id=9,
        operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE,
    )
    loan.return_item(date(2026, 1, 9), operator=object())
    assert loan.status == LoanStatus.RETURNED
    assert loan.returned_at == date(2026, 1, 9)
    with pytest.raises(ValidationError):
        loan.return_item(date(2026, 1, 12), operator=object())
    # 缺经办人必填
    fresh = Loan(
        id=2, reader_id=1, item_id=2, borrowed_at=date(2026, 1, 1),
        due_date=date(2026, 1, 10), returned_at=None, operator_id=9,
        operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE,
    )
    with pytest.raises(ValueError):
        fresh.return_item(date(2026, 1, 9), operator=None)
