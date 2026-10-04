"""LibraryItemRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model import LibraryItem


class LibraryItemRepository(ABC):
    @abstractmethod
    def get_by_id(self, item_id: int) -> Optional[LibraryItem]:
        ...

    @abstractmethod
    def get_by_barcode(self, barcode: str) -> Optional[LibraryItem]:
        ...

    @abstractmethod
    def find_available_by_title(self, title_id: int) -> list[LibraryItem]:
        """status == AVAILABLE 且未逻辑删除（BR-008 判定依据）。"""

    @abstractmethod
    def save(self, item: LibraryItem) -> LibraryItem:
        ...

    @abstractmethod
    def try_mark_borrowed(self, item_id: int, expected_version: Optional[int] = None) -> bool:
        """状态条件更新：WHERE status='AVAILABLE'。返回 False 表示并发冲突（BR-015）。"""

    @abstractmethod
    def exists_by_barcode(self, barcode: str) -> bool:
        ...
