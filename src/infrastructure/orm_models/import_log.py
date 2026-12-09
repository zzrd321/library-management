"""import_logs ORM（T21 导入批次日志）。

依据：`db/mysql/01_schema.sql` §13；`docs/api/T10-接口契约-v1.md` §5.10。
error_report 为 JSON 列，ORM 以 str 承载（服务层负责序列化/反序列化）。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.db import Base

_STATUS_CHECK = "status IN ('SUCCESS','PARTIAL','FAILED')"


class ImportLogORM(Base):
    __tablename__ = "import_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    operator_id: Mapped[Optional[int]] = mapped_column("operator_id", Integer, nullable=True)
    operator_role: Mapped[Optional[str]] = mapped_column(
        "operator_role", String(16), nullable=True
    )
    target_table: Mapped[str] = mapped_column("target_table", String(64), nullable=False)
    file_name: Mapped[Optional[str]] = mapped_column("file_name", String(255), nullable=True)
    total_rows: Mapped[int] = mapped_column("total_rows", Integer, nullable=False, default=0)
    success_rows: Mapped[int] = mapped_column("success_rows", Integer, nullable=False, default=0)
    failed_rows: Mapped[int] = mapped_column("failed_rows", Integer, nullable=False, default=0)
    error_report: Mapped[Optional[str]] = mapped_column("error_report", Text, nullable=True)
    status: Mapped[str] = mapped_column("status", String(16), nullable=False, default="SUCCESS")
    started_at: Mapped[Optional[datetime]] = mapped_column(
        "started_at", DateTime, nullable=True
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        "finished_at", DateTime, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column("created_at", DateTime, nullable=False)

    __table_args__ = (CheckConstraint(_STATUS_CHECK, name="ck_import_logs_status"),)
