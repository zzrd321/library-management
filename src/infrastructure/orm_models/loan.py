"""loans ORM（BR-002、BR-005、BR-015、BR-017）。

依据：specs/13-database-design.md §2.7、§4（uq_loans_active_item 部分唯一索引）。
borrowed_at / due_date / created_at 为 TEXT(ISO-8601)，无 Python 默认值（D-defaults-A）；
returned_at 可空（NULL 表示未归还）；operator_id 无物理外键（逻辑引用，见 §2.7）。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('ACTIVE','RETURNED')"
_ROLE_CHECK = "operator_role IN ('LIBRARIAN','SYSTEM_ADMIN')"


class LoanORM(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    item_id: Mapped[int] = mapped_column("item_id", Integer, nullable=False)
    borrowed_at: Mapped[str] = mapped_column("borrowed_at", String(10), nullable=False)
    due_date: Mapped[str] = mapped_column("due_date", String(10), nullable=False)
    returned_at: Mapped[Optional[str]] = mapped_column("returned_at", String(10), nullable=True)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="ACTIVE")
    operator_id: Mapped[int] = mapped_column("operator_id", Integer, nullable=False)
    operator_role: Mapped[str] = mapped_column("operator_role", String(16), nullable=False, default="LIBRARIAN")
    created_at: Mapped[str] = mapped_column("created_at", String(19), nullable=False)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(_STATUS_CHECK, name="ck_loans_status"),
        CheckConstraint(_ROLE_CHECK, name="ck_loans_operator_role"),
        # 同一副本同时至多一条在借记录（BR-015）：仅 ACTIVE 计入该唯一约束。
        Index(
            "uq_loans_active_item",
            "item_id",
            unique=True,
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )
