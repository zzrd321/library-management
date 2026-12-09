"""导入导出仓储（T21）。

依据：`docs/api/T10-接口契约-v1.md` §5.10。

职责：批量写入读者/副本、写 import_logs、导出 CSV 行数据。
校验与事务策略在 ``ImportExportService``；本层只做持久化与查询。
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.import_log import ImportLogORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM


class ImportExportRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ------------------------------------------------------------------ 导入写库
    def insert_readers(self, rows: list[dict]) -> None:
        for row in rows:
            self._session.add(
                ReaderORM(
                    reader_no=row["reader_no"],
                    name=row["name"],
                    reader_category=row["reader_category"],
                    contact=row.get("contact") or None,
                    grade=row.get("grade") or None,
                    department=row.get("department") or None,
                    registered_at=date.today(),
                    password_hash=None,
                    deleted=0,
                )
            )
        self._session.flush()

    def insert_items(self, rows: list[dict]) -> None:
        for row in rows:
            self._session.add(
                LibraryItemORM(
                    title_id=int(row["title_id"]),
                    barcode=row["barcode"],
                    location=row.get("location") or None,
                    item_type=row["item_type"],
                    status="AVAILABLE",
                    deleted=0,
                )
            )
        self._session.flush()

    # ------------------------------------------------------------------ 日志
    def write_log(
        self,
        *,
        operator_id: Optional[int],
        operator_role: Optional[str],
        target_table: str,
        file_name: Optional[str],
        total_rows: int,
        success_rows: int,
        failed_rows: int,
        status: str,
        errors: list[dict],
        started_at: datetime,
        finished_at: datetime,
    ) -> dict:
        orm = ImportLogORM(
            operator_id=operator_id,
            operator_role=operator_role,
            target_table=target_table,
            file_name=file_name,
            total_rows=total_rows,
            success_rows=success_rows,
            failed_rows=failed_rows,
            error_report=json.dumps(errors, ensure_ascii=False) if errors else None,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            created_at=finished_at,
        )
        self._session.add(orm)
        self._session.flush()
        return self._row(orm)

    def list_logs(self, *, page: int = 1, size: int = 20) -> tuple[list[dict], int]:
        query = self._session.query(ImportLogORM)
        total = query.count()
        rows = (
            query.order_by(ImportLogORM.id.desc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._row(orm) for orm in rows], total

    # ------------------------------------------------------------------ 导出
    def export_readers(self) -> list[dict]:
        rows = (
            self._session.query(ReaderORM)
            .filter(ReaderORM.deleted == 0)
            .order_by(ReaderORM.id.asc())
            .all()
        )
        return [
            {
                "reader_no": r.reader_no,
                "name": r.name,
                "reader_category": r.reader_category,
                "contact": r.contact or "",
                "grade": r.grade or "",
                "department": r.department or "",
            }
            for r in rows
        ]

    def export_loans(self) -> list[dict]:
        rows = (
            self._session.query(LoanORM, ReaderORM, LibraryItemORM, BookTitleORM)
            .join(ReaderORM, LoanORM.reader_id == ReaderORM.id)
            .join(LibraryItemORM, LoanORM.item_id == LibraryItemORM.id)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .order_by(LoanORM.id.asc())
            .all()
        )
        return [
            {
                "loan_id": loan.id,
                "reader_no": reader.reader_no,
                "reader_name": reader.name,
                "barcode": item.barcode,
                "title": title.title,
                "borrowed_at": loan.borrowed_at.isoformat(),
                "due_date": loan.due_date.isoformat(),
                "returned_at": loan.returned_at.isoformat() if loan.returned_at else "",
                "status": "RETURNED" if loan.returned_at else "ACTIVE",
            }
            for loan, reader, item, title in rows
        ]

    def export_fines(self) -> list[dict]:
        rows = (
            self._session.query(FineRecordORM, ReaderORM)
            .join(ReaderORM, FineRecordORM.reader_id == ReaderORM.id)
            .order_by(FineRecordORM.id.asc())
            .all()
        )
        return [
            {
                "fine_id": fine.id,
                "loan_id": fine.loan_id,
                "reader_no": reader.reader_no,
                "reader_name": reader.name,
                "item_type": fine.item_type,
                "overdue_days": fine.overdue_days,
                "amount": round(fine.amount_cents / 100.0, 2),
                "status": fine.status,
                "paid_at": fine.paid_at.isoformat() if fine.paid_at else "",
            }
            for fine, reader in rows
        ]

    # ------------------------------------------------------------------ 其他
    def exists_reader_no(self, reader_no: str) -> bool:
        return (
            self._session.query(ReaderORM.id)
            .filter(ReaderORM.reader_no == reader_no, ReaderORM.deleted == 0)
            .first()
            is not None
        )

    def exists_barcode(self, barcode: str) -> bool:
        return (
            self._session.query(LibraryItemORM.id)
            .filter(LibraryItemORM.barcode == barcode, LibraryItemORM.deleted == 0)
            .first()
            is not None
        )

    def title_exists(self, title_id: int) -> bool:
        return (
            self._session.query(BookTitleORM.id)
            .filter(BookTitleORM.id == title_id, BookTitleORM.deleted == 0)
            .first()
            is not None
        )

    @staticmethod
    def _row(orm: ImportLogORM) -> dict:
        errors = json.loads(orm.error_report) if orm.error_report else []
        return {
            "log_id": orm.id,
            "target_table": orm.target_table,
            "file_name": orm.file_name,
            "total_rows": orm.total_rows,
            "success_rows": orm.success_rows,
            "failed_rows": orm.failed_rows,
            "status": orm.status,
            "started_at": orm.started_at.isoformat() if orm.started_at else None,
            "finished_at": orm.finished_at.isoformat() if orm.finished_at else None,
            "errors": errors,
        }
