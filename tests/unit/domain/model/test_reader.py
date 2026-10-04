"""Reader / StudentReader / TeacherReader 单测。"""

from __future__ import annotations

from datetime import date, datetime

import pytest

from src.domain.common.enums import (
    LoanStatus,
    ReaderCategory,
    ReservationStatus,
    Role,
)
from src.domain.common.errors import ValidationError
from src.domain.model.borrow_card import BorrowCard
from src.domain.model.loan import Loan
from src.domain.model.reader import StudentReader, TeacherReader
from src.domain.model.reservation import Reservation


def _student(**overrides) -> StudentReader:
    base = dict(
        id=1,
        name="张三",
        category=ReaderCategory.UNDERGRADUATE,
        reader_number="20210001",
        contact="13800000000",
        registered_at=date(2026, 1, 1),
    )
    base.update(overrides)
    return StudentReader(**base)


def test_student_allowed_categories() -> None:
    assert StudentReader(
        id=1, name="x", category=ReaderCategory.UNDERGRADUATE,
        reader_number="r1", contact="c", registered_at=date(2026, 1, 1),
    ).allowed_categories() == {
        ReaderCategory.JUNIOR_COLLEGE,
        ReaderCategory.UNDERGRADUATE,
        ReaderCategory.POSTGRADUATE,
        ReaderCategory.DOCTORAL,
    }


def test_teacher_allowed_categories() -> None:
    assert TeacherReader(
        id=1, name="t", category=ReaderCategory.TEACHER,
        reader_number="t1", contact="c", registered_at=date(2026, 1, 1),
    ).allowed_categories() == {ReaderCategory.TEACHER}


def test_student_category_must_be_student() -> None:
    with pytest.raises(ValidationError):
        StudentReader(
            id=1, name="x", category=ReaderCategory.TEACHER,
            reader_number="r1", contact="c", registered_at=date(2026, 1, 1),
        )


def test_has_valid_card() -> None:
    assert _student().has_valid_card() is False  # 无卡
    card = BorrowCard(id=1, reader_id=1, card_no="C1", issued_at=date(2026, 1, 1))
    assert _student(borrow_card=card).has_valid_card() is True  # 有效卡
    card.report_lost()
    assert _student(borrow_card=card).has_valid_card() is False  # 挂失不算有效


def test_current_loan_count() -> None:
    reader = _student(id=1)
    loans = [
        Loan(id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 1),
             due_date=date(2026, 1, 31), returned_at=None, operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE),
        Loan(id=2, reader_id=1, item_id=2, borrowed_at=date(2026, 1, 2),
             due_date=date(2026, 1, 31), returned_at=None, operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE),
        Loan(id=3, reader_id=1, item_id=3, borrowed_at=date(2026, 1, 3),
             due_date=date(2026, 1, 31), returned_at=date(2026, 1, 20), operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.RETURNED),
        # 其他读者的在借不计
        Loan(id=4, reader_id=99, item_id=4, borrowed_at=date(2026, 1, 3),
             due_date=date(2026, 1, 31), returned_at=None, operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE),
    ]
    assert reader.current_loan_count(loans) == 2


def test_has_overdue() -> None:
    reader = _student(id=1)
    today = date(2026, 2, 1)
    overdue = [
        Loan(id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 1),
             due_date=date(2026, 1, 10), returned_at=None, operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE),
    ]
    assert reader.has_overdue(overdue, today) is True

    returned = [
        Loan(id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 1),
             due_date=date(2026, 1, 10), returned_at=date(2026, 1, 9), operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.RETURNED),
    ]
    assert reader.has_overdue(returned, today) is False

    not_yet = [
        Loan(id=1, reader_id=1, item_id=1, borrowed_at=date(2026, 1, 20),
             due_date=date(2026, 2, 10), returned_at=None, operator_id=9,
             operator_role=Role.LIBRARIAN, status=LoanStatus.ACTIVE),
    ]
    assert reader.has_overdue(not_yet, today) is False


def test_can_reserve_counted_by_max_reservations() -> None:
    card = BorrowCard(id=1, reader_id=1, card_no="C1", issued_at=date(2026, 1, 1))
    reader = _student(id=1, borrow_card=card)
    reservations = [
        Reservation(id=1, reader_id=1, title_id=1, created_at=datetime(2026, 1, 1, 9, 0),
                    status=ReservationStatus.WAITING),
        Reservation(id=2, reader_id=1, title_id=2, created_at=datetime(2026, 1, 2, 9, 0),
                    status=ReservationStatus.READY),
        # 他人预约不计入
        Reservation(id=3, reader_id=99, title_id=3, created_at=datetime(2026, 1, 3, 9, 0),
                    status=ReservationStatus.WAITING),
    ]
    # 本人有效预约数 = 2 < 3 → 可预约
    assert reader.can_reserve(reservations, max_reservations=3) is True
    # 等于上限 2 → 不可预约
    assert reader.can_reserve(reservations, max_reservations=2) is False
    # 无有效卡则不可预约
    assert _student().can_reserve(reservations, max_reservations=3) is False
