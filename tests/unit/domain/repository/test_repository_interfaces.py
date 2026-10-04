"""Repository 抽象接口元数据校验：均为 ABC 且抽象方法齐全。"""

from abc import ABC

from src.domain.repository import (
    BookTitleRepository,
    BorrowCardRepository,
    BorrowPolicyRepository,
    FineRecordRepository,
    FineRuleRepository,
    LibraryItemRepository,
    LoanRepository,
    ReaderRepository,
    ReservationRepository,
)

EXPECTED_ABSTRACT_METHODS = {
    ReaderRepository: {"get_by_id", "find_by_reader_no", "save", "exists_by_reader_no"},
    BorrowCardRepository: {"get_by_id", "find_by_card_no", "find_active_by_reader", "save"},
    BookTitleRepository: {"get_by_id", "find_by_keyword", "save"},
    LibraryItemRepository: {
        "get_by_id",
        "get_by_barcode",
        "find_available_by_title",
        "save",
        "try_mark_borrowed",
        "exists_by_barcode",
    },
    LoanRepository: {"get_by_id", "find_active_by_reader", "find_overdue_by_reader", "save"},
    ReservationRepository: {
        "get_by_id",
        "find_active_by_title",
        "find_active_by_reader",
        "count_active_by_reader",
        "next_in_line",
        "save",
    },
    FineRecordRepository: {"get_by_id", "find_by_loan", "find_unpaid_by_reader", "save"},
    BorrowPolicyRepository: {"get_by_category", "find_all", "save"},
    FineRuleRepository: {"get_by_item_type", "find_all", "save"},
}


def test_all_repositories_are_abc():
    for repo in EXPECTED_ABSTRACT_METHODS:
        assert issubclass(repo, ABC)


def test_abstract_methods_present():
    for repo, expected in EXPECTED_ABSTRACT_METHODS.items():
        assert expected.issubset(repo.__abstractmethods__), (
            f"{repo.__name__} missing: {expected - repo.__abstractmethods__}"
        )
