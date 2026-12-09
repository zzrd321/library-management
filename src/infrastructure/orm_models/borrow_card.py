"""borrow_cards ORM（BR-001、BR-012、BR-014）。

依据：specs/13-database-design.md §2.2、§4（uq_cards_active_reader 部分唯一索引）。
MySQL 适配（T07）：
- issued_at / updated_at 由 TEXT 改为 DATE；
- 「一人一有效证」不再依赖 SQLite 的部分索引（sqlite_where），改由库表的
  生成列 active_reader_id + 唯一索引 uq_cards_active_reader 保证；ORM 不映射该列，
  写入时由 MySQL 自动计算，因此这里删除原 Index 定义，避免在 MySQL 上退化
  成「reader_id 全表唯一」而误触发 1062。
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class BorrowCardORM(Base):
    __tablename__ = "borrow_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    card_no: Mapped[str] = mapped_column("card_no", String(32), nullable=False)
    reader_id: Mapped[int] = mapped_column("reader_id", Integer, nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="ACTIVE")
    issued_at: Mapped[date] = mapped_column("issued_at", Date, nullable=False)
    updated_at: Mapped[date] = mapped_column("updated_at", Date, nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    # 唯一性由 MySQL 生成列承担（见 db/mysql/01_schema.sql）：
    #   uq_cards_active_reader (active_reader_id)  —— 仅「未删除且未注销」的证
    #   uq_cards_alive_card_no  (alive_card_no)    —— 仅未删除的证号
