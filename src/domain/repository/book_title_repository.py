"""BookTitleRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.common.enums import ItemType
from src.domain.model import BookTitle


class BookTitleRepository(ABC):
    @abstractmethod
    def get_by_id(self, title_id: int) -> Optional[BookTitle]:
        ...

    @abstractmethod
    def find_by_keyword(
        self,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
        page: int,
        size: int,
    ) -> list[BookTitle]:
        ...

    @abstractmethod
    def count_by_keyword(
        self,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
    ) -> int:
        """统计同一检索条件下的标题总数（与 find_by_keyword 过滤条件必须一致）。"""
        ...

    @abstractmethod
    def save(self, title: BookTitle) -> BookTitle:
        ...
