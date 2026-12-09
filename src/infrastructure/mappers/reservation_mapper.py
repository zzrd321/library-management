"""ReservationORM ↔ Reservation 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.8。
MySQL 适配（T07）：created_at / ready_at / expire_at 为 DATETIME 列，与实体的
datetime 直接互转；可空列 NULL ↔ None。
"""

from __future__ import annotations

from src.domain.common.enums import ReservationStatus
from src.domain.model import Reservation
from src.infrastructure.orm_models.reservation import ReservationORM


def to_domain(orm: ReservationORM) -> Reservation:
    return Reservation(
        id=orm.id,
        reader_id=orm.reader_id,
        title_id=orm.title_id,
        created_at=orm.created_at,
        status=ReservationStatus(orm.status),
        ready_at=orm.ready_at,
        expire_at=orm.expire_at,
    )


def to_orm(reservation: Reservation) -> ReservationORM:
    return ReservationORM(
        id=reservation.id,
        reader_id=reservation.reader_id,
        title_id=reservation.title_id,
        created_at=reservation.created_at,
        status=reservation.status.value,
        ready_at=reservation.ready_at,
        expire_at=reservation.expire_at,
    )
