"""LoanRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from src.domain.model import Loan


class LoanRepository(ABC):
    @abstractmethod
    def get_by_id(self, loan_id: int) -> Optional[Loan]:
        ...

    @abstractmethod
    def find_active_by_reader(self, reader_id: int) -> list[Loan]:
        ...

    @abstractmethod
    def find_by_reader(self, reader_id: int) -> list[Loan]:
        """读者全部借阅记录（含在借与已归还历史，不过滤 status；FR-013 / UC-013）。"""
        ...

    @abstractmethod
    def find_overdue_by_reader(self, reader_id: int, today: date) -> list[Loan]:
        ...

    @abstractmethod
    def save(self, loan: Loan) -> Loan:
        ...
