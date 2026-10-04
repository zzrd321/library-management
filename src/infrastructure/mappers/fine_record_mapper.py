"""FineRecordORM ↔ FineRecord 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.11；BR-017（金额以「分」int 存储）。
daily_rate_cents / amount_cents ↔ Money.cents。item_type ↔ ItemType。
created_at 为 date（实体持有，可空）；NULL ↔ None（T-03b 注入 Clock）。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from src.domain.common.enums import FineStatus, ItemType
from src.domain.common.money import Money
from src.domain.model import FineRecord
from src.infrastructure.orm_models.fine_record import FineRecordORM


def to_domain(orm: FineRecordORM) -> FineRecord:
    return FineRecord(
        id=orm.id,
        loan_id=orm.loan_id,
        reader_id=orm.reader_id,
        item_type=ItemType(orm.item_type),
        overdue_days=orm.overdue_days,
        daily_rate=Money(orm.daily_rate_cents),
        amount=Money(orm.amount_cents),
        status=FineStatus(orm.status),
        created_at=date.fromisoformat(orm.created_at) if orm.created_at else None,
    )


def to_orm(record: FineRecord) -> FineRecordORM:
    return FineRecordORM(
        id=record.id,
        loan_id=record.loan_id,
        reader_id=record.reader_id,
        item_type=record.item_type.value,
        overdue_days=record.overdue_days,
        daily_rate_cents=record.daily_rate.cents,
        amount_cents=record.amount.cents,
        status=record.status.value,
        created_at=record.created_at.isoformat() if record.created_at else None,
    )
