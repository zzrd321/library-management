"""借阅证查询读模型（T14）。

依据：`docs/api/T10-接口契约-v1.md` §5.2；`docs/team/D-D1-接口适配层草案.md` §2（CardItem）。

列表需要读者姓名/学号，故 join ``readers``；只读，写路径仍走 ``BorrowCardRepositoryImpl``。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from src.infrastructure.orm_models.reader import ReaderORM


class CardQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self,
        *,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        reader_no: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        query = (
            self._session.query(BorrowCardORM, ReaderORM)
            .join(ReaderORM, BorrowCardORM.reader_id == ReaderORM.id)
            .filter(BorrowCardORM.deleted == 0)
        )
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(
                    BorrowCardORM.card_no.like(like),
                    ReaderORM.reader_no.like(like),
                    ReaderORM.name.like(like),
                )
            )
        if status:
            query = query.filter(BorrowCardORM.status == status)
        if reader_no:
            query = query.filter(ReaderORM.reader_no == reader_no)

        total = query.count()
        rows = (
            query.order_by(BorrowCardORM.id.asc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._row(card, reader) for card, reader in rows], total

    def get(self, card_id: int) -> Optional[dict]:
        row = (
            self._session.query(BorrowCardORM, ReaderORM)
            .join(ReaderORM, BorrowCardORM.reader_id == ReaderORM.id)
            .filter(BorrowCardORM.id == card_id, BorrowCardORM.deleted == 0)
            .first()
        )
        if row is None:
            return None
        card, reader = row
        return self._row(card, reader)

    @staticmethod
    def _row(card: BorrowCardORM, reader: ReaderORM) -> dict:
        return {
            "card_id": card.id,
            "card_no": card.card_no,
            "reader_id": card.reader_id,
            "reader_no": reader.reader_no,
            "reader_name": reader.name,
            "status": card.status,
            "issued_at": card.issued_at.isoformat(),
            "updated_at": card.updated_at.isoformat(),
        }
