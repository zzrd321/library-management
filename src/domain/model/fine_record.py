"""罚款记录聚合根（BR-003、BR-004、BR-013、Q7 裁决）。

依据：specs/05-domain-model.md §3.12；specs/02-requirements.md BR-013（仅 UNPAID）、BR-017（金额口径）。
本迭代仅产生 UNPAID 状态，PAID 留作未来扩展；金额用 Money，不得物理删除（BR-014）。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from src.domain.common.enums import FineStatus, ItemType
from src.domain.common.errors import ValidationError
from src.domain.common.money import Money


class FineRecord:
    def __init__(
        self,
        id: Optional[int],
        loan_id: int,
        reader_id: int,
        item_type: ItemType,
        overdue_days: int,
        daily_rate: Money,
        amount: Money,
        status: FineStatus = FineStatus.UNPAID,
        created_at: Optional[date] = None,
        paid_at: Optional[datetime] = None,
    ) -> None:
        self._id = id
        self._loan_id = loan_id
        self._reader_id = reader_id
        self._item_type = item_type
        self._overdue_days = overdue_days
        self._daily_rate = daily_rate
        self._amount = amount
        # 本迭代仅产生 UNPAID（Q7 裁决）；T18 起支持缴纳置 PAID
        self._status = status
        self._created_at = created_at
        self._paid_at = paid_at

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def loan_id(self) -> int:
        return self._loan_id

    @property
    def reader_id(self) -> int:
        return self._reader_id

    @property
    def item_type(self) -> ItemType:
        return self._item_type

    @property
    def overdue_days(self) -> int:
        return self._overdue_days

    @property
    def daily_rate(self) -> Money:
        return self._daily_rate

    @property
    def amount(self) -> Money:
        return self._amount

    @property
    def status(self) -> FineStatus:
        return self._status

    @property
    def created_at(self) -> Optional[date]:
        return self._created_at

    @property
    def paid_at(self) -> Optional[datetime]:
        return self._paid_at

    def is_unpaid(self) -> bool:
        return self._status == FineStatus.UNPAID

    def mark_paid(self, when: datetime) -> None:
        """缴纳罚款（T18）：UNPAID → PAID 并记录缴纳时间；已缴再缴视为冲突。"""
        if self._status is FineStatus.PAID:
            raise ValidationError("fine already paid")
        self._status = FineStatus.PAID
        self._paid_at = when
