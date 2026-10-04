"""fine_rules ORM（归 T-05 的 FineRule 实体使用）。

依据：specs/13-database-design.md §2.10。item_type 唯一；cap_cents 默认 5000；
updated_at 无 Python 默认值（D-defaults-A）。本任务仅建表，不实现 policy_mapper。
"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class FineRuleORM(Base):
    __tablename__ = "fine_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_type: Mapped[str] = mapped_column("item_type", String(16), nullable=False, unique=True)
    daily_rate_cents: Mapped[int] = mapped_column("daily_rate_cents", Integer, nullable=False)
    cap_cents: Mapped[int] = mapped_column("cap_cents", Integer, nullable=False, default=5000)
    updated_at: Mapped[str] = mapped_column("updated_at", String(19), nullable=False)
