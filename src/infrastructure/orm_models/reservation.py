"""reservations ORM（BR-008~BR-011、BR-012）。

依据：specs/13-database-design.md §2.8、§4（uq_reservations_active 部分唯一索引）。
MySQL 适配（T07）：
- created_at / ready_at / expire_at 改为 DATETIME；
- 「同一读者对同一标题至多一条有效预约」改由库表生成列 active_key
  （CONCAT(reader_id, ':', title_id)，仅 WAITING/READY 有值）+ 唯一索引保证；
  ORM 不映射该列，删除原 Index 定义以免在 MySQL 上退化为 (reader_id,title_id) 全表唯一。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('WAITING','READY','FULFILLED','CANCELLED')"


class ReservationORM(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    title_id: Mapped[int] = mapped_column("title_id", Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column("created_at", DateTime, nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="WAITING")
    ready_at: Mapped[Optional[datetime]] = mapped_column("ready_at", DateTime, nullable=True)
    expire_at: Mapped[Optional[datetime]] = mapped_column("expire_at", DateTime, nullable=True)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_STATUS_CHECK, name="ck_reservations_status"),)
