"""罚款规则策略对象（BR-003、BR-004、BR-017）。

依据：specs/05-domain-model.md §3.14；specs/02-requirements.md BR-003（日单价）、
BR-004（封顶 50.00 元）、BR-017（金额以分计、两位小数）。
FineRule 是「策略对象」，不是聚合根：无 id / deleted / version 字段。
金额全部以 Money（分）表示，计算层不出现 float / Decimal 量化。
"""

from __future__ import annotations

from datetime import datetime

from src.domain.common.enums import ItemType
from src.domain.common.errors import ValidationError
from src.domain.common.money import Money


class FineRule:
    def __init__(
        self,
        item_type: ItemType,
        daily_rate: Money,
        cap: Money,
        updated_at: datetime | None = None,
    ) -> None:
        if not isinstance(item_type, ItemType):
            raise ValidationError("item_type must be an ItemType enum member")
        if not isinstance(daily_rate, Money):
            raise ValidationError("daily_rate must be a Money instance")
        if not isinstance(cap, Money):
            raise ValidationError("cap must be a Money instance")
        if daily_rate.cents < 0:
            raise ValidationError("daily_rate.cents must be >= 0")
        if cap.cents <= 0:
            raise ValidationError("cap.cents must be > 0")
        self._item_type = item_type
        self._daily_rate = daily_rate
        self._cap = cap
        self._updated_at = updated_at

    # ---- 属性（只读） ----
    @property
    def item_type(self) -> ItemType:
        return self._item_type

    @property
    def daily_rate(self) -> Money:
        return self._daily_rate

    @property
    def cap(self) -> Money:
        return self._cap

    @property
    def updated_at(self) -> datetime | None:
        return self._updated_at

    # ---- 行为 ----
    def rate(self) -> Money:
        """日单价（便捷方法）。"""
        return self._daily_rate

    def capped(self, amount: Money) -> Money:
        """将金额按本规则封顶（BR-004）。"""
        return amount.capped(self._cap)

    def __repr__(self) -> str:
        return (
            f"FineRule(item_type={self._item_type.value}, "
            f"daily_rate={self._daily_rate!r}, cap={self._cap!r})"
        )
