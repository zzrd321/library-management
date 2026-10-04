"""FineRuleRepository 占位实现测试（T-05 前）。

覆盖：类可实例化，未实现方法抛 NotImplementedError（保证模块可 import，不 ImportError）。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.enums import ItemType
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import FineRuleRepositoryImpl


def test_impl_instantiable_and_methods_not_implemented(session):
    repo = FineRuleRepositoryImpl(session, FixedClock(date(2026, 9, 1)))

    import pytest

    with pytest.raises(NotImplementedError):
        repo.get_by_item_type(ItemType.CHINESE_BOOK)
    with pytest.raises(NotImplementedError):
        repo.find_all()
    with pytest.raises(NotImplementedError):
        repo.save(object())
