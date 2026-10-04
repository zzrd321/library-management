"""ReservationRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.8；T-03b 计划 B 约束（reservations 无 deleted，用 status 表达）。
Reservation 领域实体持有 created_at（datetime 必填），由 mapper 透传；
本层对 created_at 列（String(19)）无需注入，仅在极端 None 情况下兜底 clock.now()。
FIFO：find_active_by_title / next_in_line 均按 created_at 升序（BR-009）。
事务边界（C 约束）：不 commit/rollback。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from src.domain.model import Reservation
from src.domain.repository.reservation_repository import ReservationRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import reservation_to_domain, reservation_to_orm
from src.infrastructure.orm_models.reservation import ReservationORM
from ._base import persist

_ACTIVE_STATUSES = ("WAITING", "READY")


class ReservationRepositoryImpl(ReservationRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        orm = self._session.query(ReservationORM).filter_by(id=reservation_id).first()
        return reservation_to_domain(orm) if orm else None

    def find_active_by_title(self, title_id: int) -> List[Reservation]:
        orms = (
            self._session.query(ReservationORM)
            .filter_by(title_id=title_id)
            .filter(ReservationORM.status.in_(_ACTIVE_STATUSES))
            .order_by(ReservationORM.created_at.asc())
            .all()
        )
        return [reservation_to_domain(orm) for orm in orms]

    def find_active_by_reader(self, reader_id: int) -> List[Reservation]:
        orms = (
            self._session.query(ReservationORM)
            .filter_by(reader_id=reader_id)
            .filter(ReservationORM.status.in_(_ACTIVE_STATUSES))
            .all()
        )
        return [reservation_to_domain(orm) for orm in orms]

    def count_active_by_reader(self, reader_id: int) -> int:
        return (
            self._session.query(ReservationORM.id)
            .filter_by(reader_id=reader_id)
            .filter(ReservationORM.status.in_(_ACTIVE_STATUSES))
            .count()
        )

    def next_in_line(self, title_id: int) -> Optional[Reservation]:
        orm = (
            self._session.query(ReservationORM)
            .filter_by(title_id=title_id, status="WAITING")
            .order_by(ReservationORM.created_at.asc())
            .first()
        )
        return reservation_to_domain(orm) if orm else None

    def save(self, reservation: Reservation) -> Reservation:
        orm = reservation_to_orm(reservation)
        # Reservation 实体持有 created_at，通常由调用方传入；兜底注入（String(19) datetime）。
        if not orm.created_at:
            orm.created_at = self._clock.now().isoformat()
        persistent = persist(self._session, orm, ReservationORM)
        return reservation_to_domain(persistent)
