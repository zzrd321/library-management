"""FineRecordRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model import FineRecord


class FineRecordRepository(ABC):
    @abstractmethod
    def get_by_id(self, fine_id: int) -> Optional[FineRecord]:
        ...

    @abstractmethod
    def find_by_loan(self, loan_id: int) -> Optional[FineRecord]:
        ...

    @abstractmethod
    def find_unpaid_by_reader(self, reader_id: int) -> list[FineRecord]:
        ...

    @abstractmethod
    def save(self, record: FineRecord) -> FineRecord:
        ...
