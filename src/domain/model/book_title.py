"""图书标题聚合根（BR-007、BR-008、BR-014）。

依据：specs/05-domain-model.md §3.5；specs/02-requirements.md BR-007、BR-008、BR-014。
编目信息挂在标题上，副本与预约挂在标题下（BR-007）；仅当无 AVAILABLE 副本时允许预约（BR-008）。
"""

from __future__ import annotations

from typing import List, Optional

from src.domain.common.enums import ItemStatus, ItemType, ReservationStatus
from src.domain.common.isbn import ISBN
from src.domain.model.library_item import LibraryItem
from src.domain.model.reservation import Reservation


class BookTitle:
    def __init__(
        self,
        id: Optional[int],
        title: str,
        authors: str,
        isbn,
        publisher: Optional[str] = None,
        category_code: Optional[str] = None,
        item_type: Optional[ItemType] = None,
        items: Optional[List[LibraryItem]] = None,
        reservations: Optional[List[Reservation]] = None,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._title = title
        self._authors = authors
        self._isbn = isbn if isinstance(isbn, ISBN) else ISBN(isbn)
        self._publisher = publisher
        self._category_code = category_code
        self._item_type = item_type
        self._items = items if items is not None else []
        self._reservations = reservations if reservations is not None else []
        self._deleted = deleted

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def title(self) -> str:
        return self._title

    @property
    def authors(self) -> str:
        return self._authors

    @property
    def isbn(self) -> ISBN:
        return self._isbn

    @property
    def publisher(self) -> Optional[str]:
        return self._publisher

    @property
    def category_code(self) -> Optional[str]:
        return self._category_code

    @property
    def item_type(self) -> Optional[ItemType]:
        return self._item_type

    @property
    def items(self) -> List[LibraryItem]:
        return self._items

    @property
    def reservations(self) -> List[Reservation]:
        return self._reservations

    @property
    def deleted(self) -> bool:
        return self._deleted

    # ---- 行为 ----
    def add_item(self, item: LibraryItem) -> None:
        self._items.append(item)

    def remove_item(self, item: LibraryItem) -> None:
        self._items.remove(item)

    def available_items(self) -> List[LibraryItem]:
        return [i for i in self._items if i.status == ItemStatus.AVAILABLE and not i.deleted]

    def has_available_item(self) -> bool:
        return any(i.status == ItemStatus.AVAILABLE and not i.deleted for i in self._items)

    def next_reservation(self) -> Optional[Reservation]:
        """FIFO 队首：按 created_at 升序取第一个 WAITING 预约（BR-009）。"""
        waiting = [r for r in self._reservations if r.status == ReservationStatus.WAITING]
        if not waiting:
            return None
        waiting.sort(key=lambda r: r.created_at)
        return waiting[0]
