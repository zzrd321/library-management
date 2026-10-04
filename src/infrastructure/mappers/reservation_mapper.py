"""ReservationORM ↔ Reservation 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.8。created_at / ready_at / expire_at 为
datetime（TEXT ISO-8601）；ready_at / expire_at NULL ↔ None。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from src.domain.common.enums import ReservationStatus
from src.domain.model import Reservation
from src.infrastructure.orm_models.reservation import ReservationORM


def _to_dt(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None


def _to_iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def to_domain(orm: ReservationORM) -> Reservation:
    return Reservation(
        id=orm.id,
        reader_id=orm.reader_id,
        title_id=orm.title_id,
        created_at=datetime.fromisoformat(orm.created_at),
        status=ReservationStatus(orm.status),
        ready_at=_to_dt(orm.ready_at),
        expire_at=_to_dt(orm.expire_at),
    )


def to_orm(reservation: Reservation) -> ReservationORM:
    return ReservationORM(
        id=reservation.id,
        reader_id=reservation.reader_id,
        title_id=reservation.title_id,
        created_at=reservation.created_at.isoformat(),
        status=reservation.status.value,
        ready_at=_to_iso(reservation.ready_at),
        expire_at=_to_iso(reservation.expire_at),
    )
