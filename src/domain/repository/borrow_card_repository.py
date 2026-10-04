"""BorrowCardRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model import BorrowCard


class BorrowCardRepository(ABC):
    @abstractmethod
    def get_by_id(self, card_id: int) -> Optional[BorrowCard]:
        ...

    @abstractmethod
    def find_by_card_no(self, card_no: str) -> Optional[BorrowCard]:
        ...

    @abstractmethod
    def find_active_by_reader(self, reader_id: int) -> Optional[BorrowCard]:
        """返回该读者当前有效（ACTIVE 且未注销）的借阅证，确保至多一张（BR-001）。"""

    @abstractmethod
    def save(self, card: BorrowCard) -> BorrowCard:
        ...
