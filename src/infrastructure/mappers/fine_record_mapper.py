"""FineRecordORM ↔ FineRecord 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.11；BR-017（金额以「分」int 存储）。
MySQL 适配（T07）：created_at 为 DATETIME 列，而领域实体只关心「哪一天」，
故在边界处显式转换：读 .date()，写 datetime.combine(date, 00:00)。
"""

from __future__ import annotations

from datetime import datetime, time
from typing import Optional

from src.domain.common.enums import FineStatus, ItemType
from src.domain.common.money import Money
from src.domain.model import FineRecord
from src.infrastructure.orm_models.fine_record import FineRecordORM


def _as_date(value):
    """DATETIME 列返回 datetime（MySQL），兼容历史/测试路径下已是 date 的情况。"""
    if value is None or not isinstance(value, datetime):
        return value
    return value.date()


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
        created_at=_as_date(orm.created_at),
        paid_at=orm.paid_at,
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
        created_at=(
            datetime.combine(record.created_at, time.min) if record.created_at else None
        ),
        paid_at=record.paid_at,
    )
