"""readers ORM（单表继承 Reader / StudentReader / TeacherReader）。

依据：specs/13-database-design.md §2.1、§7.3（STI 判别列 reader_category）。
时间戳 registered_at 为 TEXT(ISO-8601 日期)，无 Python 默认值（D-defaults-A：
生成时机归 T-03b Repository 层注入 Clock）；version 保留默认 0（无时钟语义）。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_CATEGORY_CHECK = (
    "reader_category IN ('TEACHER','JUNIOR_COLLEGE','UNDERGRADUATE','POSTGRADUATE','DOCTORAL')"
)


class ReaderORM(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_no: Mapped[str] = mapped_column("reader_no", String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column("name", String(64), nullable=False)
    reader_category: Mapped[str] = mapped_column("reader_category", String(16), nullable=False)
    contact: Mapped[Optional[str]] = mapped_column("contact", String(64), nullable=True)
    grade: Mapped[Optional[str]] = mapped_column("grade", String(16), nullable=True)
    department: Mapped[Optional[str]] = mapped_column("department", String(64), nullable=True)
    registered_at: Mapped[str] = mapped_column("registered_at", String(10), nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_CATEGORY_CHECK, name="ck_readers_category"),)
