"""fine_records ORM（BR-003、BR-004、BR-013、Q7 裁决）。

依据：specs/13-database-design.md §2.11。金额以「分」(int) 存储（BR-017）；
created_at 为 TEXT(ISO-8601 日期)，可空（NULL 时由 T-03b Repository 注入 Clock）。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('UNPAID','PAID')"


class FineRecordORM(Base):
    __tablename__ = "fine_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    loan_id: Mapped[int] = mapped_column("loan_id", Integer, nullable=False)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    item_type: Mapped[str] = mapped_column("item_type", String(16), nullable=False)
    overdue_days: Mapped[int] = mapped_column("overdue_days", Integer, nullable=False)
    daily_rate_cents: Mapped[int] = mapped_column("daily_rate_cents", Integer, nullable=False)
    amount_cents: Mapped[int] = mapped_column("amount_cents", Integer, nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="UNPAID")
    created_at: Mapped[Optional[str]] = mapped_column("created_at", String(10), nullable=True)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_STATUS_CHECK, name="ck_fine_records_status"),)
