"""library_items ORM（单表继承 LibraryItem / Book / Magazine / Thesis）。

依据：specs/13-database-design.md §2.6、§7.2（STI 判别列 item_type）。
status 4 值、language 2 值均加 CHECK；子类专属列（edition/issue_no/advisor 等）可空。
无时间戳列；version 保留默认 0。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_ITEM_TYPE_CHECK = (
    "item_type IN "
    "('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS')"
)
_STATUS_CHECK = "status IN ('AVAILABLE','BORROWED','RESERVED','UNAVAILABLE')"
_LANGUAGE_CHECK = "language IS NULL OR language IN ('CHINESE','FOREIGN')"


class LibraryItemORM(Base):
    __tablename__ = "library_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    barcode: Mapped[str] = mapped_column("barcode", String(32), nullable=False, unique=True)
    title_id: Mapped[int] = mapped_column("title_id", Integer, nullable=False)
    item_type: Mapped[str] = mapped_column("item_type", String(16), nullable=False)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="AVAILABLE")
    location: Mapped[Optional[str]] = mapped_column("location", String(64), nullable=True)
    language: Mapped[Optional[str]] = mapped_column("language", String(8), nullable=True)
    edition: Mapped[Optional[str]] = mapped_column("edition", String(32), nullable=True)
    issue_no: Mapped[Optional[str]] = mapped_column("issue_no", String(32), nullable=True)
    advisor: Mapped[Optional[str]] = mapped_column("advisor", String(64), nullable=True)
    awarding_unit: Mapped[Optional[str]] = mapped_column("awarding_unit", String(128), nullable=True)
    degree: Mapped[Optional[str]] = mapped_column("degree", String(32), nullable=True)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint(_ITEM_TYPE_CHECK, name="ck_library_items_item_type"),
        CheckConstraint(_STATUS_CHECK, name="ck_library_items_status"),
        CheckConstraint(_LANGUAGE_CHECK, name="ck_library_items_language"),
    )
