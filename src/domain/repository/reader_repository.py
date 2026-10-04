"""ReaderRepository 抽象接口（领域层定义，基础设施层实现）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.model import Reader


class ReaderRepository(ABC):
    @abstractmethod
    def get_by_id(self, reader_id: int) -> Optional[Reader]:
        """逻辑删除的读者视为不存在（实现层附加 deleted = 0）。"""

    @abstractmethod
    def find_by_reader_no(self, reader_no: str) -> Optional[Reader]:
        ...

    @abstractmethod
    def save(self, reader: Reader) -> Reader:
        """持久化并返回含分配 id 的实体。"""

    @abstractmethod
    def exists_by_reader_no(self, reader_no: str) -> bool:
        ...
