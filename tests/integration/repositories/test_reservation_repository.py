"""ReservationRepository 集成测试。

覆盖：save + get_by_id、next_in_line 按 created_at 升序取队首、count_active_by_reader
统计 WAITING/READY、同一读者同一标题两条 WAITING → IntegrityError（uq_reservations_active）。
"""

from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from src.domain.common.enums import ReservationStatus
from src.domain.model import Reservation
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import ReservationRepositoryImpl


def _make_reservation(reader_id: int, title_id: int, created_at: datetime, status=ReservationStatus.WAITING) -> Reservation:
    return Reservation(
        id=None,
        reader_id=reader_id,
        title_id=title_id,
        created_at=created_at,
        status=status,
    )


def test_save_and_get_by_id(session):
    repo = ReservationRepositoryImpl(session, FixedClock(datetime(2026, 9, 1).date()))
    res = repo.save(_make_reservation(1, 100, datetime(2026, 9, 1, 10, 0)))

    assert res.id is not None
    fetched = repo.get_by_id(res.id)
    assert fetched is not None
    assert fetched.title_id == 100


def test_next_in_line_fifo(session):
    repo = ReservationRepositoryImpl(session, FixedClock(datetime(2026, 9, 1).date()))
    repo.save(_make_reservation(1, 200, datetime(2026, 9, 1, 12, 0)))  # 后到
    first = repo.save(_make_reservation(2, 200, datetime(2026, 9, 1, 9, 0)))  # 先到

    head = repo.next_in_line(200)
    assert head is not None
    assert head.id == first.id  # 队首应为 created_at 最小者


def test_count_active_by_reader(session):
    repo = ReservationRepositoryImpl(session, FixedClock(datetime(2026, 9, 1).date()))
    repo.save(_make_reservation(7, 300, datetime(2026, 9, 1, 8, 0), ReservationStatus.WAITING))
    repo.save(_make_reservation(7, 301, datetime(2026, 9, 1, 8, 5), ReservationStatus.WAITING))
    repo.save(_make_reservation(7, 302, datetime(2026, 9, 1, 8, 10), ReservationStatus.READY))

    assert repo.count_active_by_reader(7) == 3
    active = repo.find_active_by_reader(7)
    assert len(active) == 3


def test_two_waiting_same_reader_title_raises(session):
    repo = ReservationRepositoryImpl(session, FixedClock(datetime(2026, 9, 1).date()))
    repo.save(_make_reservation(8, 400, datetime(2026, 9, 1, 8, 0)))

    with pytest.raises(IntegrityError):
        repo.save(_make_reservation(8, 400, datetime(2026, 9, 1, 9, 0)))
    session.rollback()
