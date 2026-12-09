"""预约查询读模型（T17）。

依据：`docs/api/T10-接口契约-v1.md` §5.5；`docs/team/D-D1-接口适配层草案.md` §2（ReservationItem）。

`queue_position` 为该标题下有效预约（WAITING/READY）按 created_at 的 FIFO 排名，1 起；
一次查询批量算出，避免逐行 N+1。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.reader import ReaderORM
from src.infrastructure.orm_models.reservation import ReservationORM

_ACTIVE_STATUSES = ("WAITING", "READY")


class ReservationQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search(
        self,
        *,
        reader_id: Optional[int] = None,
        title_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        query = (
            self._session.query(ReservationORM, ReaderORM, BookTitleORM)
            .join(ReaderORM, ReservationORM.reader_id == ReaderORM.id)
            .join(BookTitleORM, ReservationORM.title_id == BookTitleORM.id)
        )
        if reader_id is not None:
            query = query.filter(ReservationORM.reader_id == reader_id)
        if title_id is not None:
            query = query.filter(ReservationORM.title_id == title_id)
        if status:
            query = query.filter(ReservationORM.status == status)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(
                    ReaderORM.reader_no.like(like),
                    ReaderORM.name.like(like),
                    BookTitleORM.title.like(like),
                )
            )

        total = query.count()
        rows = (
            query.order_by(ReservationORM.created_at.desc(), ReservationORM.id.desc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return self._rows(rows), total

    def get(self, reservation_id: int) -> Optional[dict]:
        row = (
            self._session.query(ReservationORM, ReaderORM, BookTitleORM)
            .join(ReaderORM, ReservationORM.reader_id == ReaderORM.id)
            .join(BookTitleORM, ReservationORM.title_id == BookTitleORM.id)
            .filter(ReservationORM.id == reservation_id)
            .first()
        )
        if row is None:
            return None
        return self._rows([row])[0]

    def ready_expired_ids(self, now: datetime) -> list[int]:
        rows = (
            self._session.query(ReservationORM.id)
            .filter(
                ReservationORM.status == "READY",
                ReservationORM.expire_at.is_not(None),
                ReservationORM.expire_at < now,
            )
            .all()
        )
        return [row[0] for row in rows]

    # ------------------------------------------------------------------ 内部
    def _rows(self, rows) -> list[dict]:
        positions = self._queue_positions({r.title_id for r, _, _ in rows})
        result: list[dict] = []
        for reservation, reader, title in rows:
            result.append(
                {
                    "reservation_id": reservation.id,
                    "reader_id": reservation.reader_id,
                    "reader_no": reader.reader_no,
                    "reader_name": reader.name,
                    "title_id": reservation.title_id,
                    "title": title.title,
                    "authors": title.authors,
                    "item_type": title.item_type,
                    "queue_position": positions.get(reservation.id),
                    "status": reservation.status,
                    "created_at": reservation.created_at.isoformat(),
                    "ready_at": reservation.ready_at.isoformat() if reservation.ready_at else None,
                    "expire_at": reservation.expire_at.isoformat() if reservation.expire_at else None,
                }
            )
        return result

    def _queue_positions(self, title_ids: set[int]) -> dict[int, Optional[int]]:
        """{reservation_id: FIFO 名次}；非有效预约不参与排名。"""
        if not title_ids:
            return {}
        rows = (
            self._session.query(ReservationORM)
            .filter(
                ReservationORM.title_id.in_(title_ids),
                ReservationORM.status.in_(_ACTIVE_STATUSES),
            )
            .order_by(ReservationORM.title_id.asc(), ReservationORM.created_at.asc())
            .all()
        )
        positions: dict[int, Optional[int]] = {}
        counters: dict[int, int] = {}
        for reservation in rows:
            counters[reservation.title_id] = counters.get(reservation.title_id, 0) + 1
            positions[reservation.id] = counters[reservation.title_id]
        return positions
