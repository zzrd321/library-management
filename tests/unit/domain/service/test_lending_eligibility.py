"""LendingEligibility 纯函数领域服务单元测试。

依据：specs/09-design-model.md §4.5；BR-002、BR-005、BR-012。
验证三项借书前置校验与纯函数一致性（可脱离 Web 框架单测）。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.enums import CardStatus, LoanStatus, ReaderCategory, Role
from src.domain.common.reader_number import ReaderNumber
from src.domain.model import BorrowCard, Loan, StudentReader
from src.domain.policy.borrow_policy import BorrowPolicy
from src.domain.service import LendingEligibility


def _reader() -> StudentReader:
    return StudentReader(
        id=1,
        name="张三",
        category=ReaderCategory.UNDERGRADUATE,
        reader_number=ReaderNumber("R1"),
        contact="",
        registered_at=date(2026, 1, 1),
    )


def _card(status=CardStatus.ACTIVE) -> BorrowCard:
    return BorrowCard(
        id=1,
        reader_id=1,
        card_no="C1",
        issued_at=date(2026, 1, 1),
        status=status,
    )


def _policy() -> BorrowPolicy:
    return BorrowPolicy(category=ReaderCategory.UNDERGRADUATE, max_books=5, loan_days=30)


def _loan(due_date: date, status=LoanStatus.ACTIVE) -> Loan:
    return Loan(
        id=1,
        reader_id=1,
        item_id=1,
        borrowed_at=date(2026, 1, 1),
        due_date=due_date,
        returned_at=None,
        operator_id=0,
        operator_role=Role.LIBRARIAN,
    )


def test_allowed_when_all_ok():
    result = LendingEligibility.check(_reader(), _card(), [], _policy(), date(2026, 10, 1))
    assert result.allowed is True
    assert result.reason is None


def test_frozen_card_not_allowed():
    result = LendingEligibility.check(
        _reader(), _card(CardStatus.FROZEN), [], _policy(), date(2026, 10, 1)
    )
    assert result.allowed is False
    assert result.reason == "CARD_NOT_ACTIVE"


def test_limit_exceeded():
    loans = [_loan(date(2026, 11, 1)) for _ in range(5)]  # 5 条 ACTIVE
    result = LendingEligibility.check(_reader(), _card(), loans, _policy(), date(2026, 10, 1))
    assert result.allowed is False
    assert result.reason == "BORROW_LIMIT_EXCEEDED"
    assert result.details == {"current": 5, "limit": 5}


def test_overdue_exists():
    loans = [_loan(date(2026, 9, 1))]  # due < today
    result = LendingEligibility.check(_reader(), _card(), loans, _policy(), date(2026, 10, 1))
    assert result.allowed is False
    assert result.reason == "OVERDUE_LOAN_EXISTS"


def test_pure_function_consistency():
    today = date(2026, 10, 1)
    first = LendingEligibility.check(_reader(), _card(), [], _policy(), today)
    second = LendingEligibility.check(_reader(), _card(), [], _policy(), today)
    assert first == second
