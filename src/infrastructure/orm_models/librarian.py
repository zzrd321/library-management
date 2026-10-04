"""librarians ORM（BR-016、G21）。

依据：specs/13-database-design.md §2.3。created_at 为 TEXT(ISO-8601 datetime)，
无 Python 默认值（D-defaults-A，归 T-03b 注入 Clock）。
"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class LibrarianORM(Base):
    __tablename__ = "librarians"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staff_no: Mapped[str] = mapped_column("staff_no", String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column("name", String(64), nullable=False)
    role: Mapped[str] = mapped_column("role", String(16), nullable=False, default="LIBRARIAN")
    created_at: Mapped[str] = mapped_column("created_at", String(19), nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)
