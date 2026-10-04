"""LibraryItemFactory 单测：item_type → 子类路由、language 推导、专属属性透传。"""

import pytest

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemType, Language
from src.domain.common.errors import ValidationError
from src.domain.factory import LibraryItemFactory
from src.domain.model import Book, Magazine, Thesis


def test_chinese_book_language_chinese():
    it = LibraryItemFactory.create(ItemType.CHINESE_BOOK, barcode=Barcode("B1"), edition="3rd")
    assert isinstance(it, Book)
    assert it.language == Language.CHINESE
    assert it.item_type() == ItemType.CHINESE_BOOK
    assert it.edition == "3rd"


def test_foreign_book_language_foreign():
    it = LibraryItemFactory.create(ItemType.FOREIGN_BOOK, barcode="B2")
    assert isinstance(it, Book)
    assert it.language == Language.FOREIGN


def test_chinese_magazine_language_chinese():
    it = LibraryItemFactory.create(ItemType.CHINESE_MAGAZINE, barcode="M1", issue_no="2026-01")
    assert isinstance(it, Magazine)
    assert it.language == Language.CHINESE
    assert it.issue_no == "2026-01"


def test_foreign_magazine_language_foreign():
    it = LibraryItemFactory.create(ItemType.FOREIGN_MAGAZINE, barcode="M2")
    assert isinstance(it, Magazine)
    assert it.language == Language.FOREIGN


def test_thesis():
    it = LibraryItemFactory.create(
        ItemType.THESIS, barcode="T1", advisor="Prof X", awarding_unit="Uni", degree="PhD"
    )
    assert isinstance(it, Thesis)
    assert it.item_type() == ItemType.THESIS
    assert it.advisor == "Prof X"
    assert it.awarding_unit == "Uni"
    assert it.degree == "PhD"


def test_invalid_item_type_raises():
    with pytest.raises(ValidationError):
        LibraryItemFactory.create("NOT_A_TYPE", barcode="X1")


def test_required_barcode_and_defaults():
    with pytest.raises(ValidationError):
        LibraryItemFactory.create(ItemType.THESIS)  # barcode 缺失
    it = LibraryItemFactory.create(ItemType.THESIS, barcode="T9")
    assert it.id is None
    assert it.deleted is False
