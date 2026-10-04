"""reservations ORM（BR-008~BR-011、BR-012）。

依据：specs/13-database-design.md §2.8、§4（uq_reservations_active 部分唯一索引）。
created_at 为 TEXT(ISO-8601 datetime)；ready_at / expire_at 可空。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('WAITING','READY','FULFILLED','CANCELLED')"


class ReservationORM(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    title_id: Mapped[int] = mapped_column("title_id", Integer, nullable=False)
    created_at: Mapped[str] = mapped_column("created_at", String(19), nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="WAITING")
    ready_at: Mapped[Optional[str]] = mapped_column("ready_at", String(19), nullable=True)
    expire_at: Mapped[Optional[str]] = mapped_column("expire_at", String(19), nullable=True)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(_STATUS_CHECK, name="ck_reservations_status"),
        # 同一读者对同一标题同时至多一条有效预约（BR-011）：
        # 仅 WAITING / READY 计入该唯一约束，CANCELLED/FULFILLED 释放名额。
        Index(
            "uq_reservations_active",
            "reader_id",
            "title_id",
            unique=True,
            sqlite_where=text("status IN ('WAITING', 'READY')"),
        ),
    )
