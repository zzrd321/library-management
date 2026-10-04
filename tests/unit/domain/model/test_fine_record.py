"""FineRecord 单测（BR-013、Q7：本迭代仅产生 UNPAID）。"""

from __future__ import annotations

from src.domain.common.enums import FineStatus, ItemType
from src.domain.common.money import Money
from src.domain.model.fine_record import FineRecord


def test_default_status_is_unpaid() -> None:
    fr = FineRecord(
        id=1, loan_id=1, reader_id=1, item_type=ItemType.CHINESE_BOOK,
        overdue_days=10, daily_rate=Money.from_yuan("0.20"),
        amount=Money.from_yuan("2.00"),
    )
    assert fr.status == FineStatus.UNPAID
    assert fr.is_unpaid() is True
    assert isinstance(fr.amount, Money)
    assert fr.amount == Money.from_yuan("2.00")
