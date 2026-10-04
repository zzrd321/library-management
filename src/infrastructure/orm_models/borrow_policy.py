"""borrow_policies ORM（归 T-04 的 BorrowPolicy 实体使用）。

依据：specs/13-database-design.md §2.9。category 唯一；updated_at 无 Python 默认值
（D-defaults-A，归 T-03b/T-04 注入 Clock）。本任务仅建表，不实现 policy_mapper。
"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class BorrowPolicyORM(Base):
    __tablename__ = "borrow_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column("category", String(16), nullable=False, unique=True)
    max_books: Mapped[int] = mapped_column("max_books", Integer, nullable=False)
    loan_days: Mapped[int] = mapped_column("loan_days", Integer, nullable=False)
    updated_at: Mapped[str] = mapped_column("updated_at", String(19), nullable=False)
