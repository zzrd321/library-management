"""ReservationRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model import Reservation


class ReservationRepository(ABC):
    @abstractmethod
    def get_by_id(self, reservation_id: int) -> Optional[Reservation]:
        ...

    @abstractmethod
    def find_active_by_title(self, title_id: int) -> list[Reservation]:
        """status in (WAITING, READY)，按 created_at 升序即 FIFO（BR-009）。"""

    @abstractmethod
    def find_active_by_reader(self, reader_id: int) -> list[Reservation]:
        ...

    @abstractmethod
    def count_active_by_reader(self, reader_id: int) -> int:
        """有效预约（WAITING/READY）计数，上限 3（BR-011）。"""

    @abstractmethod
    def next_in_line(self, title_id: int) -> Optional[Reservation]:
        """FIFO 队首（WAITING 中 created_at 最小者）。"""

    @abstractmethod
    def save(self, reservation: Reservation) -> Reservation:
        ...
