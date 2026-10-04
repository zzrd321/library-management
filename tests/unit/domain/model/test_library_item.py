"""LibraryItem 状态机单测（BR-006、BR-014）。"""

from __future__ import annotations

import pytest

from src.domain.common.enums import ItemStatus, ItemType, Language
from src.domain.common.errors import ValidationError
from src.domain.model.library_item import Book, Magazine, Thesis


def _book(language: Language = Language.CHINESE) -> Book:
    return Book(id=1, barcode="B001", location="A1", title_id=1, language=language)


def test_item_type_by_language() -> None:
    assert _book(Language.CHINESE).item_type() == ItemType.CHINESE_BOOK
    assert _book(Language.FOREIGN).item_type() == ItemType.FOREIGN_BOOK
    assert Magazine(id=2, barcode="M001", location="A2", title_id=1, language=Language.CHINESE).item_type() == ItemType.CHINESE_MAGAZINE
    assert Magazine(id=2, barcode="M002", location="A2", title_id=1, language=Language.FOREIGN).item_type() == ItemType.FOREIGN_MAGAZINE
    assert Thesis(id=3, barcode="T001", location="A3", title_id=1).item_type() == ItemType.THESIS


def test_borrow_return_cycle() -> None:
    item = _book()
    assert item.is_available() is True
    item.mark_borrowed()
    assert item.status == ItemStatus.BORROWED
    item.mark_available()
    assert item.status == ItemStatus.AVAILABLE


def test_reserve_cycle() -> None:
    item = _book()
    item.mark_reserved()
    assert item.status == ItemStatus.RESERVED
    item.mark_available()
    assert item.status == ItemStatus.AVAILABLE


def test_illegal_transitions_raise() -> None:
    item = _book()
    item.mark_borrowed()
    # BORROWED 不可再借 / 不可预约
    with pytest.raises(ValidationError):
        item.mark_borrowed()
    with pytest.raises(ValidationError):
        item.mark_reserved()
    # BORROWED → AVAILABLE 合法
    item.mark_available()
    item.mark_borrowed()


def test_unavailable_is_terminal_and_keeps_deleted() -> None:
    item = _book()
    item.mark_unavailable()
    assert item.status == ItemStatus.UNAVAILABLE
    assert item.deleted is False  # 剔旧仅置状态，不动 deleted
    assert item.is_available() is False
    # UNAVAILABLE 为终态：任何转换均抛错
    with pytest.raises(ValidationError):
        item.mark_borrowed()
    with pytest.raises(ValidationError):
        item.mark_available()
    with pytest.raises(ValidationError):
        item.mark_reserved()
