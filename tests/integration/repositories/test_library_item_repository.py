"""LibraryItemRepository 集成测试。

覆盖：get_by_barcode / find_available_by_title、try_mark_borrowed 成功（True + 状态/版本变更）、
已借出再借 → False（并发冲突）、expected_version 不匹配 → False（乐观锁）。
"""

from __future__ import annotations

from datetime import date

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemType
from src.domain.factory import LibraryItemFactory
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import LibraryItemRepositoryImpl


def _make_item(barcode: str, title_id: int) -> object:
    return LibraryItemFactory.create(
        item_type=ItemType.CHINESE_BOOK,
        item_id=None,
        barcode=Barcode(barcode),
        location="A-1",
        title_id=title_id,
    )


def test_get_by_barcode_and_find_available(session):
    repo = LibraryItemRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    item = repo.save(_make_item("B0001", title_id=10))

    by_barcode = repo.get_by_barcode("B0001")
    assert by_barcode is not None
    assert by_barcode.id == item.id

    assert repo.exists_by_barcode("B0001") is True
    assert repo.exists_by_barcode("B9999") is False

    available = repo.find_available_by_title(10)
    assert len(available) == 1
    assert available[0].id == item.id


def test_try_mark_borrowed_success(session):
    repo = LibraryItemRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    item = repo.save(_make_item("B0010", title_id=20))

    assert repo.try_mark_borrowed(item.id) is True
    fetched = repo.get_by_id(item.id)
    assert fetched.status.value == "BORROWED"


def test_try_mark_borrowed_conflict_when_already_borrowed(session):
    repo = LibraryItemRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    item = repo.save(_make_item("B0020", title_id=30))
    assert repo.try_mark_borrowed(item.id) is True

    # 已被借出（status != AVAILABLE），状态条件更新失败。
    assert repo.try_mark_borrowed(item.id) is False


def test_try_mark_borrowed_version_mismatch(session):
    repo = LibraryItemRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    item = repo.save(_make_item("B0030", title_id=40))

    # 期望版本与当前版本(0)不符 → 更新失败。
    assert repo.try_mark_borrowed(item.id, expected_version=999) is False
