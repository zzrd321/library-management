"""FineRule 领域策略对象单测（BR-003、BR-004、BR-017）。"""

from __future__ import annotations

from datetime import datetime

import pytest

from src.domain.common.enums import ItemType
from src.domain.common.errors import ValidationError
from src.domain.common.money import Money
from src.domain.policy.fine_rule import FineRule


def _rule() -> FineRule:
    return FineRule(
        item_type=ItemType.CHINESE_BOOK,
        daily_rate=Money(20),
        cap=Money(5000),
    )


def test_construction_and_accessors() -> None:
    r = _rule()
    assert r.item_type == ItemType.CHINESE_BOOK
    assert r.daily_rate == Money(20)
    assert r.cap == Money(5000)
    assert r.rate() == Money(20)


def test_capped_below_cap_kept() -> None:
    r = _rule()
    assert r.capped(Money(200)) == Money(200)


def test_capped_above_cap_clamped() -> None:
    r = _rule()
    # 6000 分 > 封顶 5000 分 → 封顶
    assert r.capped(Money(6000)) == Money(5000)


@pytest.mark.parametrize(
    "kwargs",
    [
        # 非法 item_type（字符串非枚举）
        dict(item_type="CHINESE_BOOK", daily_rate=Money(20), cap=Money(5000)),
        # daily_rate 非 Money
        dict(item_type=ItemType.CHINESE_BOOK, daily_rate=20, cap=Money(5000)),
        # cap 非 Money
        dict(item_type=ItemType.CHINESE_BOOK, daily_rate=Money(20), cap=5000),
        # daily_rate < 0
        dict(item_type=ItemType.CHINESE_BOOK, daily_rate=Money(-1), cap=Money(5000)),
        # cap <= 0
        dict(item_type=ItemType.CHINESE_BOOK, daily_rate=Money(20), cap=Money(0)),
    ],
)
def test_validation(kwargs: dict) -> None:
    with pytest.raises(ValidationError):
        FineRule(**kwargs)


def test_updated_at_optional() -> None:
    r = FineRule(ItemType.THESIS, Money(50), Money(5000), updated_at=datetime(2026, 1, 1))
    assert r.updated_at == datetime(2026, 1, 1)
    r2 = FineRule(ItemType.THESIS, Money(50), Money(5000))
    assert r2.updated_at is None


def test_repr() -> None:
    assert "FineRule(item_type=CHINESE_BOOK" in repr(_rule())
