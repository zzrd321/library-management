"""罚款查询读模型（T18）。

依据：`docs/api/T10-接口契约-v1.md` §5.6；`docs/team/D-D1-接口适配层草案.md` §2
（FineItem / FineSummary）。

金额以「元」返回（库内存「分」）；`paid_at` 为缴纳时间（DATETIME）。
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM


class FineQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self,
        *,
        reader_id: Optional[int] = None,
        card_no: Optional[str] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        query = self._base_query()
        if reader_id is not None:
            query = query.filter(FineRecordORM.reader_id == reader_id)
        if card_no:
            query = query.filter(
                FineRecordORM.reader_id.in_(
                    self._session.query(BorrowCardORM.reader_id).filter(
                        BorrowCardORM.card_no == card_no,
                        BorrowCardORM.deleted == 0,
                    )
                )
            )
        if status:
            query = query.filter(FineRecordORM.status == status)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(
                    ReaderORM.reader_no.like(like),
                    ReaderORM.name.like(like),
                    BookTitleORM.title.like(like),
                )
            )
        if date_from is not None:
            query = query.filter(
                FineRecordORM.created_at >= datetime.combine(date_from, time.min)
            )
        if date_to is not None:
            query = query.filter(
                FineRecordORM.created_at <= datetime.combine(date_to, time.max)
            )

        total = query.count()
        rows = (
            query.order_by(FineRecordORM.id.desc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._row(*row) for row in rows], total

    def get(self, fine_id: int) -> Optional[dict]:
        row = self._base_query().filter(FineRecordORM.id == fine_id).first()
        if row is None:
            return None
        return self._row(*row)

    def summary(self, now: datetime) -> dict:
        month_start = datetime(now.year, now.month, 1)
        unpaid_count, unpaid_cents = (
            self._session.query(
                func.count(FineRecordORM.id),
                func.coalesce(func.sum(FineRecordORM.amount_cents), 0),
            )
            .filter(FineRecordORM.status == "UNPAID")
            .one()
        )
        paid_count, paid_cents = (
            self._session.query(
                func.count(FineRecordORM.id),
                func.coalesce(func.sum(FineRecordORM.amount_cents), 0),
            )
            .filter(FineRecordORM.status == "PAID", FineRecordORM.paid_at >= month_start)
            .one()
        )
        return {
            "month": now.strftime("%Y-%m"),
            "unpaid_count": int(unpaid_count),
            "unpaid_amount": round(int(unpaid_cents) / 100.0, 2),
            "paid_this_month_count": int(paid_count),
            "paid_this_month_amount": round(int(paid_cents) / 100.0, 2),
            "generated_at": now.isoformat(timespec="seconds"),
        }

    # ------------------------------------------------------------------ 内部
    def _base_query(self):
        return (
            self._session.query(
                FineRecordORM,
                ReaderORM,
                LoanORM,
                LibraryItemORM,
                BookTitleORM,
            )
            .join(ReaderORM, FineRecordORM.reader_id == ReaderORM.id)
            .outerjoin(LoanORM, FineRecordORM.loan_id == LoanORM.id)
            .outerjoin(LibraryItemORM, LoanORM.item_id == LibraryItemORM.id)
            .outerjoin(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
        )

    @staticmethod
    def _row(
        fine: FineRecordORM,
        reader: ReaderORM,
        loan: Optional[LoanORM],
        item: Optional[LibraryItemORM],
        title: Optional[BookTitleORM],
    ) -> dict:
        return {
            "fine_id": fine.id,
            "loan_id": fine.loan_id,
            "reader_id": fine.reader_id,
            "reader_no": reader.reader_no,
            "reader_name": reader.name,
            "item_barcode": item.barcode if item else None,
            "title": title.title if title else None,
            "item_type": fine.item_type,
            "overdue_days": fine.overdue_days,
            "daily_rate": round(fine.daily_rate_cents / 100.0, 2),
            "amount": round(fine.amount_cents / 100.0, 2),
            "status": fine.status,
            "created_at": fine.created_at.isoformat() if fine.created_at else None,
            "paid_at": fine.paid_at.isoformat() if fine.paid_at else None,
        }
