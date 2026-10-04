"""Reservation 状态机单测（BR-010、BR-011）。"""

from __future__ import annotations

from datetime import datetime

import pytest

from src.domain.common.enums import ReservationStatus
from src.domain.common.errors import ValidationError
from src.domain.model.reservation import Reservation


def _waiting() -> Reservation:
    return Reservation(id=1, reader_id=1, title_id=1, created_at=datetime(2026, 1, 1, 9, 0))


def test_mark_ready_retention_period_3_days() -> None:
    res = _waiting()
    ready_time = datetime(2026, 1, 2, 9, 0)
    res.mark_ready(ready_time)
    assert res.status == ReservationStatus.READY
    assert res.ready_at == ready_time
    assert res.expire_at == datetime(2026, 1, 5, 9, 0)  # ready_time + 3 天


def test_is_expired() -> None:
    res = _waiting()
    res.mark_ready(datetime(2026, 1, 2, 9, 0))
    assert res.is_expired(datetime(2026, 1, 5, 9, 0)) is False  # 临界日未超
    assert res.is_expired(datetime(2026, 1, 6, 9, 0)) is True


def test_cancel_and_fulfill() -> None:
    res = _waiting()
    res.cancel(reason="DUPLICATE")
    assert res.status == ReservationStatus.CANCELLED
    # 取消后不可再分配
    with pytest.raises(ValidationError):
        res.mark_ready(datetime(2026, 1, 2, 9, 0))

    ready = _waiting()
    ready.mark_ready(datetime(2026, 1, 2, 9, 0))
    ready.fulfill()
    assert ready.status == ReservationStatus.FULFILLED
    # 仅 READY 可 fulfill
    with pytest.raises(ValidationError):
        _waiting().fulfill()
