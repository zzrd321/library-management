"""统计查询读模型（T20）。

依据：`docs/api/T10-接口契约-v1.md` §5.9；`docs/team/D-D1-接口适配层草案.md` §2（StatsOverview 等）。

全部为只读聚合查询；不使用 A 的视图（团队文档裁决：先用 ORM 聚合，视图作为二期）。
读者角色一律 403（安全口径 G-12e：全馆数据不向读者下发）。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM


class StatsQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def overview(self, today: date) -> dict:
        reader_count = self._scalar(
            self._session.query(func.count(ReaderORM.id)).filter(ReaderORM.deleted == 0)
        )
        title_count = self._scalar(
            self._session.query(func.count(BookTitleORM.id)).filter(BookTitleORM.deleted == 0)
        )
        item_count = self._scalar(
            self._session.query(func.count(LibraryItemORM.id)).filter(
                LibraryItemORM.deleted == 0
            )
        )
        available_item_count = self._scalar(
            self._session.query(func.count(LibraryItemORM.id)).filter(
                LibraryItemORM.deleted == 0, LibraryItemORM.status == "AVAILABLE"
            )
        )
        active_loans = self._scalar(
            self._session.query(func.count(LoanORM.id)).filter(LoanORM.returned_at.is_(None))
        )
        today_borrowed = self._scalar(
            self._session.query(func.count(LoanORM.id)).filter(LoanORM.borrowed_at == today)
        )
        today_returned = self._scalar(
            self._session.query(func.count(LoanORM.id)).filter(LoanORM.returned_at == today)
        )
        overdue_loans = self._scalar(
            self._session.query(func.count(LoanORM.id)).filter(
                LoanORM.returned_at.is_(None), LoanORM.due_date < today
            )
        )
        unpaid_fines, unpaid_cents = (
            self._session.query(
                func.count(FineRecordORM.id),
                func.coalesce(func.sum(FineRecordORM.amount_cents), 0),
            )
            .filter(FineRecordORM.status == "UNPAID")
            .one()
        )
        waiting_reservations = self._scalar(
            self._session.query(func.count(ReservationORM.id)).filter(
                ReservationORM.status == "WAITING"
            )
        )
        ready_reservations = self._scalar(
            self._session.query(func.count(ReservationORM.id)).filter(
                ReservationORM.status == "READY"
            )
        )
        return {
            "reader_count": reader_count,
            "title_count": title_count,
            "item_count": item_count,
            "available_item_count": available_item_count,
            "active_loans": active_loans,
            "today_borrowed": today_borrowed,
            "today_returned": today_returned,
            "overdue_loans": overdue_loans,
            "unpaid_fines": int(unpaid_fines),
            "unpaid_amount": round(int(unpaid_cents) / 100.0, 2),
            "waiting_reservations": waiting_reservations,
            "ready_reservations": ready_reservations,
        }

    def trend(self, days: int, today: date) -> list[dict]:
        start = today - timedelta(days=days - 1)
        borrows = dict(
            self._session.query(LoanORM.borrowed_at, func.count(LoanORM.id))
            .filter(LoanORM.borrowed_at >= start, LoanORM.borrowed_at <= today)
            .group_by(LoanORM.borrowed_at)
            .all()
        )
        returns = dict(
            self._session.query(LoanORM.returned_at, func.count(LoanORM.id))
            .filter(LoanORM.returned_at.is_not(None), LoanORM.returned_at >= start)
            .group_by(LoanORM.returned_at)
            .all()
        )
        result = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            result.append(
                {
                    "date": day.isoformat(),
                    "borrowed": int(borrows.get(day, 0)),
                    "returned": int(returns.get(day, 0)),
                }
            )
        return result

    def top_books(self, limit: int) -> list[dict]:
        rows = (
            self._session.query(
                BookTitleORM.id,
                BookTitleORM.title,
                BookTitleORM.authors,
                BookTitleORM.item_type,
                func.count(LoanORM.id),
            )
            .join(LibraryItemORM, LibraryItemORM.title_id == BookTitleORM.id)
            .join(LoanORM, LoanORM.item_id == LibraryItemORM.id)
            .group_by(
                BookTitleORM.id,
                BookTitleORM.title,
                BookTitleORM.authors,
                BookTitleORM.item_type,
            )
            .order_by(func.count(LoanORM.id).desc(), BookTitleORM.id.asc())
            .limit(limit)
            .all()
        )
        return [
            {
                "title_id": title_id,
                "title": title,
                "authors": authors,
                "item_type": item_type,
                "borrow_count": int(count),
            }
            for title_id, title, authors, item_type, count in rows
        ]

    def categories(self) -> list[dict]:
        rows = (
            self._session.query(LibraryItemORM.item_type, func.count(LoanORM.id))
            .join(LoanORM, LoanORM.item_id == LibraryItemORM.id)
            .group_by(LibraryItemORM.item_type)
            .order_by(func.count(LoanORM.id).desc())
            .all()
        )
        return [{"item_type": item_type, "borrow_count": int(count)} for item_type, count in rows]

    def overdue(self, limit: int, today: date) -> list[dict]:
        rows = (
            self._session.query(
                LoanORM,
                ReaderORM,
                LibraryItemORM,
                BookTitleORM,
            )
            .join(ReaderORM, LoanORM.reader_id == ReaderORM.id)
            .join(LibraryItemORM, LoanORM.item_id == LibraryItemORM.id)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .filter(LoanORM.returned_at.is_(None), LoanORM.due_date < today)
            .order_by(LoanORM.due_date.asc())
            .limit(limit)
            .all()
        )
        return [
            {
                "loan_id": loan.id,
                "reader_id": reader.id,
                "reader_no": reader.reader_no,
                "reader_name": reader.name,
                "item_barcode": item.barcode,
                "title": title.title,
                "due_date": loan.due_date.isoformat(),
                "overdue_days": (today - loan.due_date).days,
                "estimated_fine": 0.0,
            }
            for loan, reader, item, title in rows
        ]

    @staticmethod
    def _scalar(query) -> int:
        value = query.scalar()
        return int(value or 0)
