"""FineRecordRepository 集成测试。

覆盖：save + get_by_id、find_unpaid_by_reader 仅返回 UNPAID（含一条 PAID 对照）。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.enums import FineStatus, ItemType
from src.domain.common.money import Money
from src.domain.model import FineRecord
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import FineRecordRepositoryImpl


def _make_fine(reader_id: int, status: FineStatus, created_at: date | None = None) -> FineRecord:
    return FineRecord(
        id=None,
        loan_id=1,
        reader_id=reader_id,
        item_type=ItemType.CHINESE_BOOK,
        overdue_days=3,
        daily_rate=Money(100),
        amount=Money(300),
        status=status,
        created_at=created_at,
    )


def test_save_and_get_by_id(session):
    repo = FineRecordRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    fine = repo.save(_make_fine(1, FineStatus.UNPAID, created_at=None))

    assert fine.id is not None
    fetched = repo.get_by_id(fine.id)
    assert fetched is not None
    assert fetched.status == FineStatus.UNPAID
    # created_at 为 None 时由 Repository 注入 FixedClock 日期。
    assert fetched.created_at == date(2026, 9, 1)


def test_find_unpaid_by_reader(session):
    repo = FineRecordRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_fine(2, FineStatus.UNPAID))
    repo.save(_make_fine(2, FineStatus.PAID))
    repo.save(_make_fine(3, FineStatus.UNPAID))

    unpaid = repo.find_unpaid_by_reader(2)
    assert len(unpaid) == 1
    assert unpaid[0].status == FineStatus.UNPAID
    # reader 2 的 PAID 罚款被排除；reader 3 的独立 UNPAID 罚款单独返回。
    unpaid_3 = repo.find_unpaid_by_reader(3)
    assert len(unpaid_3) == 1
    assert unpaid_3[0].reader_id == 3
    assert unpaid_3[0].status == FineStatus.UNPAID

    assert repo.find_by_loan(1) is not None
