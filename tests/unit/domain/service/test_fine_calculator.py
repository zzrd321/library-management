"""FineCalculator 领域服务单测（BR-003、BR-004、BR-013、BR-017）。

重点：calculate 未超期返回 None（非 Money(0)）；return rule.capped(amount)；
规则缺失抛 ConfigurationError；纯函数无副作用。
"""

from __future__ import annotations

from datetime import date

import pytest

from src.domain.common.enums import ItemType, LoanStatus, Role
from src.domain.common.errors import ConfigurationError
from src.domain.common.money import Money
from src.domain.model.loan import Loan
from src.domain.policy.fine_rule import FineRule
from src.domain.service.fine_calculator import FineCalculator


def _loan(due_date: date, item_id: int = 1) -> Loan:
    return Loan(
        id=item_id,
        reader_id=1,
        item_id=item_id,
        borrowed_at=date(2026, 9, 1),
        due_date=due_date,
        returned_at=None,
        operator_id=9,
        operator_role=Role.LIBRARIAN,
        status=LoanStatus.ACTIVE,
    )


def _chinese_rule() -> FineRule:
    return FineRule(ItemType.CHINESE_BOOK, Money(20), Money(5000))


def _thesis_rule() -> FineRule:
    return FineRule(ItemType.THESIS, Money(50), Money(5000))


# ---- overdue_days ----
def test_overdue_days_same_day() -> None:
    assert FineCalculator.overdue_days(_loan(date(2026, 10, 1)), date(2026, 10, 1)) == 0


def test_overdue_days_positive() -> None:
    assert FineCalculator.overdue_days(_loan(date(2026, 10, 1)), date(2026, 10, 5)) == 4


def test_overdue_days_early_return_is_zero() -> None:
    assert FineCalculator.overdue_days(_loan(date(2026, 10, 1)), date(2026, 9, 25)) == 0


# ---- calculate ----
def test_calculate_no_overdue_returns_none() -> None:
    # 未超期：返回 None 而非 Money(0)
    assert FineCalculator.calculate(_loan(date(2026, 9, 21)), date(2026, 9, 21), _chinese_rule()) is None
    assert FineCalculator.calculate(_loan(date(2026, 9, 21)), date(2026, 9, 15), _chinese_rule()) is None


def test_calculate_scenario_a_chinese_10_days() -> None:
    # 中文书 20 分/天 × 10 天 = 200 分 = 2.00 元（未封顶）
    result = FineCalculator.calculate(_loan(date(2026, 9, 21)), date(2026, 10, 1), _chinese_rule())
    assert result == Money(200)


def test_calculate_scenario_b_chinese_capped() -> None:
    # 超期 400 天中文书：20 × 400 = 8000 分 > 封顶 5000 → 封顶
    result = FineCalculator.calculate(_loan(date(2026, 1, 1)), date(2027, 2, 5), _chinese_rule())
    assert result == Money(5000)


def test_calculate_scenario_c_thesis_capped() -> None:
    # 论文超期 200 天：50 × 200 = 10000 > 5000 → 封顶
    result = FineCalculator.calculate(_loan(date(2026, 1, 1)), date(2026, 7, 20), _thesis_rule())
    assert result == Money(5000)


# ---- calculate_for_reader ----
def test_calculate_for_reader_mixed_only_overdue() -> None:
    loans = [
        (_loan(date(2026, 9, 21), item_id=1), ItemType.CHINESE_BOOK),   # 超期 10 天
        (_loan(date(2026, 10, 1), item_id=2), ItemType.CHINESE_BOOK),   # 未超期
    ]
    rules = [_chinese_rule()]
    results = FineCalculator.calculate_for_reader(loans, rules, date(2026, 10, 1))
    # 仅第 1 条超期入结果
    assert len(results) == 1
    loan, amount = results[0]
    assert loan.id == 1
    assert amount == Money(200)


def test_calculate_for_reader_missing_rule_raises() -> None:
    loans = [(_loan(date(2026, 9, 21), item_id=1), ItemType.CHINESE_BOOK)]
    # 空规则列表 → 缺规则 → ConfigurationError
    with pytest.raises(ConfigurationError):
        FineCalculator.calculate_for_reader(loans, [], date(2026, 10, 1))


# ---- 纯函数无副作用 ----
def test_pure_function_idempotent() -> None:
    loan = _loan(date(2026, 9, 21))
    rule = _chinese_rule()
    first = FineCalculator.calculate(loan, date(2026, 10, 1), rule)
    second = FineCalculator.calculate(loan, date(2026, 10, 1), rule)
    assert first == second == Money(200)
