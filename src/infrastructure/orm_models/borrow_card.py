"""borrow_cards ORM（BR-001、BR-012、BR-014）。

依据：specs/13-database-design.md §2.2、§4（uq_cards_active_reader 部分唯一索引）。
issed_at / updated_at 为 TEXT(ISO-8601 日期)，无 Python 默认值（D-defaults-A）。
"""

from __future__ import annotations

from sqlalchemy import Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class BorrowCardORM(Base):
    __tablename__ = "borrow_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    card_no: Mapped[str] = mapped_column("card_no", String(32), nullable=False, unique=True)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="ACTIVE")
    issued_at: Mapped[str] = mapped_column("issued_at", String(10), nullable=False)
    updated_at: Mapped[str] = mapped_column("updated_at", String(10), nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (
        # 同一读者至多一张有效借阅证（BR-001）：注销(CANCELLED)证保留 deleted=0，
        # 不计入该唯一约束（13-database-design.md §4）。
        Index(
            "uq_cards_active_reader",
            "reader_id",
            unique=True,
            sqlite_where=text("deleted = 0 AND status <> 'CANCELLED'"),
        ),
    )
