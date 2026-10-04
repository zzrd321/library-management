"""BookTitle 聚合根单测（BR-007、BR-008、BR-009）。"""

from __future__ import annotations

from datetime import datetime

from src.domain.common.enums import ItemType, Language, ReservationStatus
from src.domain.model.book_title import BookTitle
from src.domain.model.library_item import Book
from src.domain.model.reservation import Reservation


def _title() -> BookTitle:
    return BookTitle(id=1, title="软件工程", authors="张", isbn="9787111", item_type=ItemType.CHINESE_BOOK)


def _book(item_id: int) -> Book:
    return Book(id=item_id, barcode=f"B{item_id}", location="A", title_id=1, language=Language.CHINESE)


def test_available_items_and_has_available_item() -> None:
    title = _title()
    a = _book(1)
    b = _book(2)
    b.mark_borrowed()
    title.add_item(a)
    title.add_item(b)
    assert title.has_available_item() is True
    assert [i.id for i in title.available_items()] == [1]
    a.mark_borrowed()
    assert title.has_available_item() is False


def test_next_reservation_fifo() -> None:
    title = _title()
    r1 = Reservation(id=1, reader_id=1, title_id=1, created_at=datetime(2026, 1, 1, 9, 0), status=ReservationStatus.WAITING)
    r2 = Reservation(id=2, reader_id=2, title_id=1, created_at=datetime(2026, 1, 2, 9, 0), status=ReservationStatus.WAITING)
    title._reservations = [r1, r2]  # noqa: SLF001 直接注入队列便于断言
    assert title.next_reservation() is r1  # 先到先得
    r1.cancel(reason="x")
    assert title.next_reservation() is r2
    r2.cancel(reason="x")
    assert title.next_reservation() is None


def test_remove_item() -> None:
    title = _title()
    a = _book(1)
    title.add_item(a)
    title.remove_item(a)
    assert title.items == []
