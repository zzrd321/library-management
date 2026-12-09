"""借阅记录查询读模型（T16）。

依据：`docs/api/T10-接口契约-v1.md` §5.4；`docs/team/D-D1-接口适配层草案.md` §2（LoanItem）。

一次 join 出读者/副本/书目/罚款，避免逐行查询（团队文档「列表接口禁止 N+1」）。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM


class LoanQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self,
        *,
        reader_id: Optional[int] = None,
        card_no: Optional[str] = None,
        barcode: Optional[str] = None,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        overdue_only: bool = False,
        borrowed_from: Optional[date] = None,
        borrowed_to: Optional[date] = None,
        page: int = 1,
        size: int = 20,
        today: Optional[date] = None,
    ) -> tuple[list[dict], int]:
        query = self._base_query()
        if reader_id is not None:
            query = query.filter(LoanORM.reader_id == reader_id)
        if card_no:
            query = query.filter(
                LoanORM.reader_id.in_(
                    select(BorrowCardORM.reader_id).where(
                        BorrowCardORM.card_no == card_no,
                        BorrowCardORM.deleted == 0,
                    )
                )
            )
        if barcode:
            query = query.filter(LibraryItemORM.barcode == barcode)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(
                    ReaderORM.reader_no.like(like),
                    ReaderORM.name.like(like),
                    BookTitleORM.title.like(like),
                    LibraryItemORM.barcode.like(like),
                )
            )
        if status:
            if status.upper() == "ACTIVE":
                query = query.filter(LoanORM.returned_at.is_(None))
            elif status.upper() == "RETURNED":
                query = query.filter(LoanORM.returned_at.is_not(None))
        if overdue_only:
            query = query.filter(
                LoanORM.returned_at.is_(None),
                LoanORM.due_date < (today or date.today()),
            )
        if borrowed_from is not None:
            query = query.filter(LoanORM.borrowed_at >= borrowed_from)
        if borrowed_to is not None:
            query = query.filter(LoanORM.borrowed_at <= borrowed_to)

        total = query.count()
        rows = (
            query.order_by(LoanORM.id.desc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._row(*row, today=today or date.today()) for row in rows], total

    def get(self, loan_id: int, *, today: Optional[date] = None) -> Optional[dict]:
        row = self._base_query().filter(LoanORM.id == loan_id).first()
        if row is None:
            return None
        return self._row(*row, today=today or date.today())

    # ------------------------------------------------------------------ 内部
    def _base_query(self):
        return (
            self._session.query(
                LoanORM,
                ReaderORM,
                LibraryItemORM,
                BookTitleORM,
                FineRecordORM,
            )
            .join(ReaderORM, LoanORM.reader_id == ReaderORM.id)
            .join(LibraryItemORM, LoanORM.item_id == LibraryItemORM.id)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .outerjoin(FineRecordORM, FineRecordORM.loan_id == LoanORM.id)
        )

    @staticmethod
    def _row(
        loan: LoanORM,
        reader: ReaderORM,
        item: LibraryItemORM,
        title: BookTitleORM,
        fine: Optional[FineRecordORM],
        *,
        today: date,
    ) -> dict:
        returned_at = loan.returned_at
        if returned_at is None:
            is_overdue = loan.due_date < today
            overdue_days = max((today - loan.due_date).days, 0)
        else:
            is_overdue = returned_at > loan.due_date
            overdue_days = max((returned_at - loan.due_date).days, 0)

        return {
            "loan_id": loan.id,
            "reader_id": loan.reader_id,
            "reader_no": reader.reader_no,
            "reader_name": reader.name,
            "item_barcode": item.barcode,
            "title": title.title,
            "item_type": item.item_type,
            "borrowed_at": loan.borrowed_at.isoformat(),
            "due_date": loan.due_date.isoformat(),
            "returned_at": returned_at.isoformat() if returned_at else None,
            "status": "RETURNED" if returned_at else "ACTIVE",
            "is_overdue": is_overdue,
            "overdue_days": overdue_days,
            "fine_id": fine.id if fine else None,
            "fine_amount": round(fine.amount_cents / 100.0, 2) if fine else 0.0,
            "fine_status": fine.status if fine else None,
            "operator_id": loan.operator_id,
        }
