"""9 个枚举取值与 specs/14-api-spec.md §1.4 严格一致。"""

from __future__ import annotations

from src.domain.common.enums import (
    CardStatus,
    FineStatus,
    ItemStatus,
    ItemType,
    Language,
    LoanStatus,
    ReaderCategory,
    ReservationStatus,
    Role,
)


def test_reader_category_values() -> None:
    assert [m.value for m in ReaderCategory] == [
        "JUNIOR_COLLEGE",
        "UNDERGRADUATE",
        "POSTGRADUATE",
        "DOCTORAL",
        "TEACHER",
    ]


def test_card_status_values() -> None:
    assert [m.value for m in CardStatus] == ["ACTIVE", "LOST", "FROZEN", "CANCELLED"]


def test_item_status_values() -> None:
    assert [m.value for m in ItemStatus] == [
        "AVAILABLE",
        "BORROWED",
        "RESERVED",
        "UNAVAILABLE",
    ]


def test_item_type_values() -> None:
    assert [m.value for m in ItemType] == [
        "CHINESE_BOOK",
        "FOREIGN_BOOK",
        "CHINESE_MAGAZINE",
        "FOREIGN_MAGAZINE",
        "THESIS",
    ]


def test_language_values() -> None:
    assert [m.value for m in Language] == ["CHINESE", "FOREIGN"]


def test_loan_status_values() -> None:
    assert [m.value for m in LoanStatus] == ["ACTIVE", "RETURNED"]


def test_reservation_status_values() -> None:
    assert [m.value for m in ReservationStatus] == [
        "WAITING",
        "READY",
        "CANCELLED",
        "FULFILLED",
    ]


def test_fine_status_values() -> None:
    assert [m.value for m in FineStatus] == ["UNPAID", "PAID"]


def test_role_values() -> None:
    assert [m.value for m in Role] == ["READER", "LIBRARIAN", "SYSTEM_ADMIN"]
