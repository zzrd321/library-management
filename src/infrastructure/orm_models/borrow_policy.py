"""borrow_policies ORM（归 T-04 的 BorrowPolicy 实体使用）。

依据：specs/13-database-design.md §2.9。category 唯一。
MySQL 适配（T07）：updated_at 改为 DATETIME（由 Repository 经 Clock 注入）。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class BorrowPolicyORM(Base):
    __tablename__ = "borrow_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column("category", String(16), nullable=False, unique=True)
    max_books: Mapped[int] = mapped_column("max_books", Integer, nullable=False)
    loan_days: Mapped[int] = mapped_column("loan_days", Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column("updated_at", DateTime, nullable=False)
