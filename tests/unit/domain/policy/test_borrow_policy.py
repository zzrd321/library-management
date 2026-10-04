"""BorrowPolicy 领域策略对象单测（BR-002、FR-016、T-02b 鸭子类型约定）。"""

from __future__ import annotations

from datetime import date, datetime

import pytest

from src.domain.common.enums import ReaderCategory
from src.domain.common.errors import ValidationError
from src.domain.policy.borrow_policy import BorrowPolicy

# C. 5 条默认种子规则（category → (max_books, loan_days)）
_EXPECTED: dict[ReaderCategory, tuple[int, int]] = {
    ReaderCategory.JUNIOR_COLLEGE: (3, 30),
    ReaderCategory.UNDERGRADUATE: (5, 30),
    ReaderCategory.POSTGRADUATE: (10, 60),
    ReaderCategory.DOCTORAL: (15, 60),
    ReaderCategory.TEACHER: (20, 90),
}


@pytest.mark.parametrize("category,expected", list(_EXPECTED.items()))
def test_max_books_and_loan_days(category: ReaderCategory, expected: tuple[int, int]) -> None:
    max_books, loan_days = expected
    p = BorrowPolicy(category=category, max_books=max_books, loan_days=loan_days)
    assert p.category == category
    assert p.max_books == max_books
    assert p.loan_days == loan_days


def test_within_limit() -> None:
    p = BorrowPolicy(ReaderCategory.UNDERGRADUATE, max_books=5, loan_days=30)
    assert p.within_limit(4) is True
    assert p.within_limit(5) is False
    assert p.within_limit(0) is True


def test_due_date_from_natural_days() -> None:
    p = BorrowPolicy(ReaderCategory.UNDERGRADUATE, max_books=5, loan_days=30)
    assert p.due_date_from(date(2026, 10, 1)) == date(2026, 10, 31)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(category=ReaderCategory.UNDERGRADUATE, max_books=0, loan_days=30),
        dict(category=ReaderCategory.UNDERGRADUATE, max_books=5, loan_days=-1),
    ],
)
def test_validation_positive_int(kwargs: dict) -> None:
    with pytest.raises(ValidationError):
        BorrowPolicy(**kwargs)


def test_validation_category_not_enum() -> None:
    with pytest.raises(ValidationError):
        BorrowPolicy(category="UNDERGRADUATE", max_books=5, loan_days=30)


def test_loan_days_is_int_for_duck_typing() -> None:
    p = BorrowPolicy(ReaderCategory.UNDERGRADUATE, max_books=5, loan_days=30)
    # Loan.create 直接读取 policy.loan_days 计算应还日期（T-02b 鸭子类型约定）
    assert isinstance(p.loan_days, int)
    assert p.loan_days == 30


def test_updated_at_optional_and_roundtrip() -> None:
    p = BorrowPolicy(
        ReaderCategory.TEACHER,
        max_books=20,
        loan_days=90,
        updated_at=datetime(2026, 1, 1, 12, 0, 0),
    )
    assert p.updated_at == datetime(2026, 1, 1, 12, 0, 0)
    p2 = BorrowPolicy(ReaderCategory.TEACHER, max_books=20, loan_days=90)
    assert p2.updated_at is None


def test_repr() -> None:
    p = BorrowPolicy(ReaderCategory.DOCTORAL, max_books=15, loan_days=60)
    assert "BorrowPolicy(category=DOCTORAL" in repr(p)
