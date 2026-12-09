"""librarians ORM（BR-016、G21）。

依据：specs/13-database-design.md §2.3。
MySQL 适配（T07）：created_at 改为 DATETIME；staff_no 唯一性由生成列
alive_staff_no 保证（逻辑删除后可复用工号）；password_hash 供 T11 认证使用。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class LibrarianORM(Base):
    __tablename__ = "librarians"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staff_no: Mapped[str] = mapped_column("staff_no", String(32), nullable=False)
    name: Mapped[str] = mapped_column("name", String(64), nullable=False)
    role: Mapped[str] = mapped_column("role", String(16), nullable=False, default="LIBRARIAN")
    password_hash: Mapped[Optional[str]] = mapped_column("password_hash", String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column("created_at", DateTime, nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)
