"""Money 值对象单元测试（含 BR-003 / BR-004 / BR-017 金额口径）。"""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.domain.common.money import Money


def test_from_yuan_returns_cents() -> None:
    assert Money.from_yuan("2.00").cents == 200
    assert Money.from_yuan(Decimal("2.00")).cents == 200
    assert Money.from_yuan(5).cents == 500


def test_from_yuan_as_yuan_roundtrip() -> None:
    # 双向一致（元↔分经 Decimal，无浮点误差）
    assert Money.from_yuan("2.00").as_yuan() == Decimal("2.00")
    assert Money.from_yuan("0.20").as_yuan() == Decimal("0.20")
    assert Money.from_yuan("50.00").as_yuan() == Decimal("50.00")


def test_daily_rate_times_days() -> None:
    # 0.20 元/天 × 10 天 = 2.00 元（T-05 日单价 × 逾期天数）
    assert Money.from_yuan("0.20") * 10 == Money.from_yuan("2.00")
    assert 10 * Money.from_yuan("0.20") == Money.from_yuan("2.00")


def test_capped_to_50() -> None:
    cap = Money.from_yuan("50.00")
    # 封顶 50.00（BR-004）
    assert Money.from_yuan("60.00").capped(cap) == cap
    assert Money.from_yuan("30.00").capped(cap) == Money.from_yuan("30.00")


def test_add_sub_eq_lt() -> None:
    a = Money.from_yuan("1.00")
    b = Money.from_yuan("2.00")
    assert a + b == Money.from_yuan("3.00")
    assert b - a == a
    assert a < b
    assert a != b
    assert Money.from_yuan("1.00") == Money.from_yuan("1.00")
    assert a <= b and b >= a


def test_mul_requires_int() -> None:
    with pytest.raises(TypeError):
        _ = Money.from_yuan("1.00") * 1.5  # type: ignore[operator]
    with pytest.raises(TypeError):
        _ = 1.5 * Money.from_yuan("1.00")  # type: ignore[operator]
