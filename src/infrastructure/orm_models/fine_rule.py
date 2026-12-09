"""fine_rules ORM（归 T-05 的 FineRule 实体使用）。

依据：specs/13-database-design.md §2.10。item_type 唯一；cap_cents 默认 5000。
MySQL 适配（T07）：updated_at 改为 DATETIME（由 Repository 经 Clock 注入）。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class FineRuleORM(Base):
    __tablename__ = "fine_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_type: Mapped[str] = mapped_column("item_type", String(16), nullable=False, unique=True)
    daily_rate_cents: Mapped[int] = mapped_column("daily_rate_cents", Integer, nullable=False)
    cap_cents: Mapped[int] = mapped_column("cap_cents", Integer, nullable=False, default=5000)
    updated_at: Mapped[datetime] = mapped_column("updated_at", DateTime, nullable=False)
