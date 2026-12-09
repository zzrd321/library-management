"""readers ORM（单表继承 Reader / StudentReader / TeacherReader）。

依据：specs/13-database-design.md §2.1、§7.3（STI 判别列 reader_category）。
MySQL 适配（T07）：
- registered_at 由 TEXT 改为 DATE（与 db/mysql/01_schema.sql 一致）；
- reader_no 的唯一性由生成列 alive_reader_no 保证（逻辑删除后可复用学号），
  故此处不再声明 unique=True；
- password_hash 为认证列（T11：bcrypt），NULL 表示该读者不可登录。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import CheckConstraint, Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_CATEGORY_CHECK = (
    "reader_category IN ('TEACHER','JUNIOR_COLLEGE','UNDERGRADUATE','POSTGRADUATE','DOCTORAL')"
)


class ReaderORM(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reader_no: Mapped[str] = mapped_column("reader_no", String(32), nullable=False)
    name: Mapped[str] = mapped_column("name", String(64), nullable=False)
    reader_category: Mapped[str] = mapped_column("reader_category", String(16), nullable=False)
    contact: Mapped[Optional[str]] = mapped_column("contact", String(64), nullable=True)
    grade: Mapped[Optional[str]] = mapped_column("grade", String(16), nullable=True)
    department: Mapped[Optional[str]] = mapped_column("department", String(64), nullable=True)
    registered_at: Mapped[date] = mapped_column("registered_at", Date, nullable=False)
    password_hash: Mapped[Optional[str]] = mapped_column("password_hash", String(255), nullable=True)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)

    __table_args__ = (CheckConstraint(_CATEGORY_CHECK, name="ck_readers_category"),)
