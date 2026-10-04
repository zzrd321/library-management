"""ReservationQueue 纯函数领域服务测试（不依赖 Repository/Session/Clock）。"""

from __future__ import annotations

import pytest
from datetime import date, datetime, timedelta

from src.domain.common.enums import (
    ItemStatus,
    Language,
    ReaderCategory,
    ReservationStatus,
)
from src.domain.common.errors import ReservationNotAllowed
from src.domain.model import Book, BookTitle, Reservation, StudentReader
from src.domain.service.reservation_queue import ReservationQueue

NOW = datetime(2026, 10, 1, 12, 0, 0)


def _reader(rid: int = 1) -> StudentReader:
    return StudentReader(
        id=rid,
        name=f"R{rid}",
        category=ReaderCategory.UNDERGRADUATE,
        reader_number=f"RN{rid}",
        contact="c",
        registered_at=date(2026, 1, 1),
    )


def _title(tid: int = 1, with_available: bool = False) -> BookTitle:
    status = ItemStatus.AVAILABLE if with_available else ItemStatus.BORROWED
    item = Book(
        id=1,
        barcode="B1",
        location="L",
        title_id=tid,
        status=status,
        language=Language.CHINESE,
    )
    return BookTitle(id=tid, title="T", authors="A", isbn="978-1", items=[item])


def _reservation(
    rid: int = 1,
    tid: int = 1,
    status: ReservationStatus = ReservationStatus.WAITING,
    created_at: datetime = NOW,
) -> Reservation:
    return Reservation(
        id=None, reader_id=rid, title_id=tid, created_at=created_at, status=status
    )


# ---- enqueue ----

def test_enqueue_success_when_no_available_item():
    res = ReservationQueue.enqueue(_title(), _reader(), [], NOW)
    assert res.status == ReservationStatus.WAITING
    assert res.reader_id == 1 and res.title_id == 1
    assert res.ready_at is None and res.expire_at is None


def test_enqueue_rejected_when_available_exists():
    with pytest.raises(ReservationNotAllowed) as exc:
        ReservationQueue.enqueue(_title(with_available=True), _reader(), [], NOW)
    assert exc.value.details["reason"] == "AVAILABLE_EXISTS"


def test_enqueue_rejected_when_limit_reached():
    active = [_reservation(tid=1) for _ in range(3)]
    with pytest.raises(ReservationNotAllowed) as exc:
        ReservationQueue.enqueue(_title(tid=1), _reader(), active, NOW)
    assert exc.value.details["reason"] == "LIMIT_REACHED"


def test_enqueue_rejected_when_duplicate():
    active = [_reservation(rid=1, tid=1, status=ReservationStatus.WAITING)]
    with pytest.raises(ReservationNotAllowed) as exc:
        ReservationQueue.enqueue(_title(tid=1), _reader(), active, NOW)
    assert exc.value.details["reason"] == "DUPLICATE"


# ---- allocate ----

def test_allocate_promotes_head_and_reserves_item():
    head = _reservation(rid=1, tid=1, status=ReservationStatus.WAITING, created_at=NOW)
    title = _title(tid=1, with_available=False)  # 仅占位，集合以 reservations 为准
    item = Book(
        id=1,
        barcode="B1",
        location="L",
        title_id=1,
        status=ItemStatus.AVAILABLE,
        language=Language.CHINESE,
    )
    result = ReservationQueue.allocate(title, [head], item, NOW)
    assert result is head
    assert result.status == ReservationStatus.READY
    assert result.expire_at == NOW + timedelta(days=3)
    assert item.status == ItemStatus.RESERVED


def test_allocate_returns_none_without_queue():
    title = _title(tid=1, with_available=False)
    item = Book(
        id=1,
        barcode="B1",
        location="L",
        title_id=1,
        status=ItemStatus.AVAILABLE,
        language=Language.CHINESE,
    )
    assert ReservationQueue.allocate(title, [], item, NOW) is None
    assert item.status == ItemStatus.AVAILABLE


# ---- release_expired ----

def test_release_expired_cancels_and_promotes_next():
    expired = Reservation(
        id=1,
        reader_id=1,
        title_id=1,
        created_at=NOW - timedelta(days=5),
        status=ReservationStatus.READY,
        ready_at=NOW - timedelta(days=5),
        expire_at=NOW - timedelta(days=2),
    )
    waiting = _reservation(rid=2, tid=1, status=ReservationStatus.WAITING, created_at=NOW - timedelta(days=4))
    title = _title(tid=1, with_available=False)  # 仅占位
    cancelled = ReservationQueue.release_expired(title, [expired, waiting], NOW)
    assert len(cancelled) == 1 and cancelled[0] is expired
    assert expired.status == ReservationStatus.CANCELLED
    assert waiting.status == ReservationStatus.READY


def test_release_expired_empty_when_none_expired():
    ready = Reservation(
        id=1,
        reader_id=1,
        title_id=1,
        created_at=NOW,
        status=ReservationStatus.READY,
        ready_at=NOW,
        expire_at=NOW + timedelta(days=3),
    )
    title = _title(tid=1, with_available=False)
    assert ReservationQueue.release_expired(title, [ready], NOW) == []
    assert ready.status == ReservationStatus.READY


# ---- next_in_line ----

def test_next_in_line_returns_fifo_head():
    older = _reservation(rid=1, tid=1, status=ReservationStatus.WAITING, created_at=NOW - timedelta(hours=2))
    newer = _reservation(rid=2, tid=1, status=ReservationStatus.WAITING, created_at=NOW - timedelta(hours=1))
    ready = _reservation(rid=3, tid=1, status=ReservationStatus.READY, created_at=NOW)
    assert ReservationQueue.next_in_line([older, newer, ready]) is older


def test_next_in_line_empty_returns_none():
    assert ReservationQueue.next_in_line([]) is None


# ---- pure function consistency ----

def test_enqueue_pure_function_consistency():
    a = ReservationQueue.enqueue(_title(), _reader(), [], NOW)
    b = ReservationQueue.enqueue(_title(), _reader(), [], NOW)
    assert a.status == b.status == ReservationStatus.WAITING
