"""loans ORM（BR-002、BR-005、BR-015、BR-017）。

依据：specs/13-database-design.md §2.7、§4（uq_loans_active_item 部分唯一索引）。
MySQL 适配（T07）：
- borrowed_at / due_date / returned_at 改为 DATE，created_at 改为 DATETIME；
- 「同一副本仅一条 ACTIVE 借阅」不再用 SQLite 部分索引，改由库表生成列
  active_item_id + 唯一索引 uq_loans_active_item 保证；ORM 不映射该列，
  删除原 Index 定义以免在 MySQL 上退化为 item_id 全表唯一。
operator_id 仍为多态逻辑引用（无物理外键，见 §2.7）。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import CheckConstraint, Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('ACTIVE','RETURNED')"
_ROLE_CHECK = "operator_role IN ('LIBRARIAN','SYSTEM_ADMIN')"


class LoanORM(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    item_id: Mapped[int] = mapped_column("item_id", Integer, nullable=False)
    borrowed_at: Mapped[date] = mapped_column("borrowed_at", Date, nullable=False)
    due_date: Mapped[date] = mapped_column("due_date", Date, nullable=False)
    returned_at: Mapped[Optional[date]] = mapped_column("returned_at", Date, nullable=True)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="ACTIVE")
    operator_id: Mapped[int] = mapped_column("operator_id", Integer, nullable=False)
    operator_role: Mapped[str] = mapped_column("operator_role", String(16), nullable=False, default="LIBRARIAN")
    created_at: Mapped[datetime] = mapped_column("created_at", DateTime, nullable=False)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(_STATUS_CHECK, name="ck_loans_status"),
        CheckConstraint(_ROLE_CHECK, name="ck_loans_operator_role"),
    )
