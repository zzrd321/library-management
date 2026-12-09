"""馆藏副本抽象基类与子类（Book/Magazine/Thesis）及状态机（BR-006、BR-007）。

依据：specs/05-domain-model.md §3.6~§3.9；specs/02-requirements.md BR-006、BR-007、BR-014。
状态机封装于实体内，禁止外部直接赋值 status；UNAVAILABLE 为终态。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemStatus, ItemType, Language
from src.domain.common.errors import ValidationError


class LibraryItem(ABC):
    def __init__(
        self,
        id: Optional[int],
        barcode,
        location: str,
        title_id: int,
        status: ItemStatus = ItemStatus.AVAILABLE,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._barcode = barcode if isinstance(barcode, Barcode) else Barcode(barcode)
        self._location = location
        self._title_id = title_id
        self._status = status
        self._deleted = deleted

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def barcode(self) -> Barcode:
        return self._barcode

    @property
    def location(self) -> str:
        return self._location

    @property
    def title_id(self) -> int:
        return self._title_id

    @property
    def status(self) -> ItemStatus:
        return self._status

    @property
    def deleted(self) -> bool:
        return self._deleted

    # ---- 行为 ----
    def is_available(self) -> bool:
        return self._status == ItemStatus.AVAILABLE and not self._deleted

    def mark_borrowed(self) -> None:
        if self._status != ItemStatus.AVAILABLE:
            raise ValidationError("only AVAILABLE item can be borrowed")
        self._status = ItemStatus.BORROWED

    def mark_available(self) -> None:
        if self._status not in (ItemStatus.BORROWED, ItemStatus.RESERVED):
            raise ValidationError("item can only return to AVAILABLE from BORROWED/RESERVED")
        self._status = ItemStatus.AVAILABLE

    def mark_reserved(self) -> None:
        if self._status != ItemStatus.AVAILABLE:
            raise ValidationError("only AVAILABLE item can be reserved")
        self._status = ItemStatus.RESERVED

    def mark_unavailable(self) -> None:
        """剔旧/下架：仅置状态为终态 UNAVAILABLE，不动 deleted。

        理由：13-database-design 中副本逻辑删除由 deleted 标记承载，与状态解耦，
        以便历史状态可保留（BR-014）。
        """
        self._status = ItemStatus.UNAVAILABLE

    def deactivate(self) -> None:
        """剔旧（T15）：逻辑删除 + 置 UNAVAILABLE；是否允许由应用服务层判定。"""
        self._deleted = True
        self._status = ItemStatus.UNAVAILABLE

    @abstractmethod
    def item_type(self) -> ItemType:
        ...


class Book(LibraryItem):
    def __init__(self, *args, language: Language, edition: Optional[str] = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._language = language
        self._edition = edition

    @property
    def language(self) -> Language:
        return self._language

    @property
    def edition(self) -> Optional[str]:
        return self._edition

    def item_type(self) -> ItemType:
        return ItemType.CHINESE_BOOK if self._language == Language.CHINESE else ItemType.FOREIGN_BOOK


class Magazine(LibraryItem):
    def __init__(self, *args, language: Language, issue_no: Optional[str] = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._language = language
        self._issue_no = issue_no

    @property
    def language(self) -> Language:
        return self._language

    @property
    def issue_no(self) -> Optional[str]:
        return self._issue_no

    def item_type(self) -> ItemType:
        return (
            ItemType.CHINESE_MAGAZINE if self._language == Language.CHINESE else ItemType.FOREIGN_MAGAZINE
        )


class Thesis(LibraryItem):
    def __init__(
        self,
        *args,
        advisor: Optional[str] = None,
        awarding_unit: Optional[str] = None,
        degree: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._advisor = advisor
        self._awarding_unit = awarding_unit
        self._degree = degree

    @property
    def advisor(self) -> Optional[str]:
        return self._advisor

    @property
    def awarding_unit(self) -> Optional[str]:
        return self._awarding_unit

    @property
    def degree(self) -> Optional[str]:
        return self._degree

    def item_type(self) -> ItemType:
        return ItemType.THESIS
