"""book_titles ORM（BR-007、BR-008）。

依据：specs/13-database-design.md §2.5。item_type 可空（书目级编目可能尚未确定载体类型）。
MySQL 适配（T07）：created_at 改为 DATETIME（由 Repository 经 Clock 注入）。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_ITEM_TYPE_CHECK = (
    "item_type IS NULL OR item_type IN "
    "('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS')"
)


class BookTitleORM(Base):
    __tablename__ = "book_titles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column("title", String(255), nullable=False)
    authors: Mapped[str] = mapped_column("authors", String(255), nullable=False)
    isbn: Mapped[Optional[str]] = mapped_column("isbn", String(20), nullable=True)
    publisher: Mapped[Optional[str]] = mapped_column("publisher", String(128), nullable=True)
    category_code: Mapped[Optional[str]] = mapped_column("category_code", String(16), nullable=True)
    item_type: Mapped[Optional[str]] = mapped_column("item_type", String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column("created_at", DateTime, nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_ITEM_TYPE_CHECK, name="ck_book_titles_item_type"),)
