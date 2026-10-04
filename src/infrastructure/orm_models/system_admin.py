"""system_admins ORM（BR-016、G21）。

依据：specs/13-database-design.md §2.4。created_at 无 Python 默认值（D-defaults-A）。
"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base


class SystemAdminORM(Base):
    __tablename__ = "system_admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staff_no: Mapped[str] = mapped_column("staff_no", String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column("name", String(64), nullable=False)
    role: Mapped[str] = mapped_column("role", String(16), nullable=False, default="SYSTEM_ADMIN")
    created_at: Mapped[str] = mapped_column("created_at", String(19), nullable=False)
    deleted: Mapped[int] = mapped_column("deleted", Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column("version", Integer, nullable=False, default=0)
