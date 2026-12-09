"""读者查询读模型（T13）：列表筛选 + 聚合字段，供 ``/readers`` 系列接口使用。

依据：`docs/api/T10-接口契约-v1.md` §5.1（D 的字段清单）；
      `docs/team/D-D1-接口适配层草案.md` §2（ReaderListItem / ReaderDetail / ReaderWorkbenchCard）。

设计取舍：
- **批量聚合**：先分页查主表，再按本页 reader_id 批量查借阅证/在借/罚款/预约，
  避免 N+1（团队文档「列表接口先按页查主表，再批量查关联」）；
- 返回 ``dict``（读模型），由 Pydantic DTO 在 API 边界校验字段，读写两侧解耦；
- 金额以「元」返回（数据库存「分」）。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.borrow_policy import BorrowPolicyORM
from src.infrastructure.orm_models.fine_record import FineRecordORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.loan import LoanORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM

_ACTIVE_RESERVATION_STATUSES = ("WAITING", "READY")
_DEFAULT_MAX_BOOKS = 0
_DEFAULT_LOAN_DAYS = 0


class ReaderQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ------------------------------------------------------------------ 列表
    def search(
        self,
        *,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        card_status: Optional[str] = None,
        has_overdue: bool = False,
        include_deleted: bool = False,
        page: int = 1,
        size: int = 20,
        today: Optional[date] = None,
    ) -> tuple[list[dict], int]:
        query = self._filtered_query(
            keyword=keyword,
            category=category,
            card_status=card_status,
            has_overdue=has_overdue,
            include_deleted=include_deleted,
            today=today,
        )
        total = query.count()
        rows = (
            query.order_by(ReaderORM.id.asc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return self._assemble(rows, today=today), total

    # ------------------------------------------------------------------ 详情
    def get_detail(self, reader_id: int, *, today: Optional[date] = None) -> Optional[dict]:
        reader = (
            self._session.query(ReaderORM)
            .filter(ReaderORM.id == reader_id, ReaderORM.deleted == 0)
            .first()
        )
        if reader is None:
            return None

        item = self._assemble([reader], today=today)[0]
        card = self._latest_card(reader.id)
        policies = self._policy_map()
        item["loan_days"] = policies.get(reader.reader_category, (0, _DEFAULT_LOAN_DAYS))[1]
        item["card"] = (
            {
                "card_no": card.card_no,
                "status": card.status,
                "issued_at": card.issued_at.isoformat(),
            }
            if card is not None
            else None
        )
        item["active_loans"] = self._active_loan_rows(reader.id)
        return item

    # ------------------------------------------------------------------ 工作台
    def find_by_card_no(self, card_no: str, *, today: Optional[date] = None) -> Optional[dict]:
        """按证号返回工作台读者卡（含额度/在借/逾期/欠费/预约）。

        注销/冻结的证也返回（前端提示状态）；证不存在返回 None。
        """
        card = (
            self._session.query(BorrowCardORM)
            .filter(BorrowCardORM.card_no == card_no, BorrowCardORM.deleted == 0)
            .first()
        )
        if card is None:
            return None

        reader = (
            self._session.query(ReaderORM)
            .filter(ReaderORM.id == card.reader_id, ReaderORM.deleted == 0)
            .first()
        )
        if reader is None:
            return None

        item = self._assemble([reader], today=today)[0]
        policies = self._policy_map()
        max_books, loan_days = policies.get(
            reader.reader_category, (_DEFAULT_MAX_BOOKS, _DEFAULT_LOAN_DAYS)
        )
        return {
            "reader_id": item["reader_id"],
            "reader_no": item["reader_no"],
            "name": item["name"],
            "reader_category": item["reader_category"],
            "card_no": card.card_no,
            "card_status": card.status,
            "max_books": max_books,
            "loan_days": loan_days,
            "active_count": item["active_count"],
            "overdue_count": item["overdue_count"],
            "max_overdue_days": item["max_overdue_days"],
            "active_reservations": item["active_reservations"],
            "unpaid_amount": item["unpaid_amount"],
        }

    # ------------------------------------------------------------------ 内部
    def _filtered_query(
        self,
        *,
        keyword: Optional[str],
        category: Optional[str],
        card_status: Optional[str],
        has_overdue: bool,
        include_deleted: bool,
        today: Optional[date],
    ):
        query = self._session.query(ReaderORM)
        if not include_deleted:
            query = query.filter(ReaderORM.deleted == 0)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(
                    ReaderORM.reader_no.like(like),
                    ReaderORM.name.like(like),
                    ReaderORM.contact.like(like),
                )
            )
        if category:
            query = query.filter(ReaderORM.reader_category == category)
        if card_status:
            active_holders = select(BorrowCardORM.reader_id).where(
                BorrowCardORM.deleted == 0
            )
            if card_status.upper() == "NONE":
                query = query.filter(ReaderORM.id.not_in(active_holders.where(
                    BorrowCardORM.status == "ACTIVE"
                )))
            else:
                query = query.filter(
                    ReaderORM.id.in_(active_holders.where(BorrowCardORM.status == card_status))
                )
        if has_overdue:
            overdue_holders = select(LoanORM.reader_id).where(
                LoanORM.status == "ACTIVE",
                LoanORM.due_date < (today or date.today()),
            )
            query = query.filter(ReaderORM.id.in_(overdue_holders))
        return query

    def _assemble(self, readers: list[ReaderORM], *, today: Optional[date] = None) -> list[dict]:
        if not readers:
            return []
        ids = [r.id for r in readers]
        day = today or date.today()
        cards = self._cards_map(ids)
        loans = self._loans_by_reader(ids)
        fines = self._unpaid_fine_map(ids)
        reservations = self._reservation_count_map(ids)
        policies = self._policy_map()

        result: list[dict] = []
        for r in readers:
            reader_loans = loans.get(r.id, [])
            active = [loan for loan in reader_loans if loan.status == "ACTIVE"]
            overdue_days = [
                (day - loan.due_date).days for loan in active if loan.due_date < day
            ]
            max_books, _ = policies.get(r.reader_category, (_DEFAULT_MAX_BOOKS, 0))
            card = cards.get(r.id)
            result.append(
                {
                    "reader_id": r.id,
                    "reader_no": r.reader_no,
                    "name": r.name,
                    "reader_category": r.reader_category,
                    "contact": r.contact,
                    "grade": r.grade,
                    "department": r.department,
                    "registered_at": r.registered_at.isoformat(),
                    "deleted": r.deleted,
                    "card_no": card.card_no if card else None,
                    "card_status": card.status if card else None,
                    "active_count": len(active),
                    "max_books": max_books,
                    "overdue_count": len(overdue_days),
                    "max_overdue_days": max(overdue_days, default=0),
                    "unpaid_amount": round(fines.get(r.id, 0) / 100.0, 2),
                    "active_reservations": reservations.get(r.id, 0),
                }
            )
        return result

    def _cards_map(self, ids: list[int]) -> dict[int, BorrowCardORM]:
        cards: dict[int, BorrowCardORM] = {}
        rows = (
            self._session.query(BorrowCardORM)
            .filter(BorrowCardORM.reader_id.in_(ids), BorrowCardORM.deleted == 0)
            .order_by(BorrowCardORM.issued_at.desc(), BorrowCardORM.id.desc())
            .all()
        )
        for card in rows:
            cards.setdefault(card.reader_id, card)
        return cards

    def _loans_by_reader(self, ids: list[int]) -> dict[int, list[LoanORM]]:
        result: dict[int, list[LoanORM]] = {}
        rows = (
            self._session.query(LoanORM)
            .filter(LoanORM.reader_id.in_(ids))
            .order_by(LoanORM.due_date.asc())
            .all()
        )
        for loan in rows:
            result.setdefault(loan.reader_id, []).append(loan)
        return result

    def _unpaid_fine_map(self, ids: list[int]) -> dict[int, int]:
        rows = (
            self._session.query(
                FineRecordORM.reader_id, func.coalesce(func.sum(FineRecordORM.amount_cents), 0)
            )
            .filter(FineRecordORM.reader_id.in_(ids), FineRecordORM.status == "UNPAID")
            .group_by(FineRecordORM.reader_id)
            .all()
        )
        return {reader_id: int(total) for reader_id, total in rows}

    def _reservation_count_map(self, ids: list[int]) -> dict[int, int]:
        rows = (
            self._session.query(ReservationORM.reader_id, func.count(ReservationORM.id))
            .filter(
                ReservationORM.reader_id.in_(ids),
                ReservationORM.status.in_(_ACTIVE_RESERVATION_STATUSES),
            )
            .group_by(ReservationORM.reader_id)
            .all()
        )
        return {reader_id: int(count) for reader_id, count in rows}

    def _policy_map(self) -> dict[str, tuple[int, int]]:
        rows = self._session.query(BorrowPolicyORM).all()
        return {row.category: (row.max_books, row.loan_days) for row in rows}

    def _latest_card(self, reader_id: int) -> Optional[BorrowCardORM]:
        return (
            self._session.query(BorrowCardORM)
            .filter(BorrowCardORM.reader_id == reader_id, BorrowCardORM.deleted == 0)
            .order_by(BorrowCardORM.issued_at.desc(), BorrowCardORM.id.desc())
            .first()
        )

    def _active_loan_rows(self, reader_id: int) -> list[dict]:
        rows = (
            self._session.query(LoanORM, LibraryItemORM.barcode, BookTitleORM.title)
            .join(LibraryItemORM, LoanORM.item_id == LibraryItemORM.id)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .filter(LoanORM.reader_id == reader_id, LoanORM.status == "ACTIVE")
            .order_by(LoanORM.due_date.asc())
            .all()
        )
        return [
            {
                "loan_id": loan.id,
                "item_barcode": barcode,
                "title": title,
                "borrowed_at": loan.borrowed_at.isoformat(),
                "due_date": loan.due_date.isoformat(),
            }
            for loan, barcode, title in rows
        ]
