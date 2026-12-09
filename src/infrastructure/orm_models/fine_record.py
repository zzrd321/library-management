"""fine_records ORM（BR-003、BR-004、BR-013、Q7 裁决）。

依据：specs/13-database-design.md §2.11。金额以「分」(int) 存储（BR-017）。
MySQL 适配（T07）：
- created_at 改为 DATETIME（可空，NULL 时由 Repository 注入 Clock）；
- 新增 paid_at（T18 缴纳时写入，PAID 状态必填由库表 CHECK 约束兜底）；
- paid_at 由 B 的 T18 使用，此处先建映射，避免后续改表。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Integer, String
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
    created_at: Mapped[Optional[datetime]] = mapped_column("created_at", DateTime, nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column("paid_at", DateTime, nullable=True)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_STATUS_CHECK, name="ck_fine_records_status"),)
