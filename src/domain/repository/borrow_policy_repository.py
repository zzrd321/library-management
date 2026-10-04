"""BorrowPolicyRepository 抽象接口（领域层定义，基础设施层实现）。

注：BorrowPolicy 实体由 T-04 实现，此处仅声明接口；返回类型用 TYPE_CHECKING 前向引用，
避免本任务 import 尚未存在的 src.domain.policy 包。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

from src.domain.common.enums import ReaderCategory

if TYPE_CHECKING:
    from src.domain.policy.borrow_policy import BorrowPolicy


class BorrowPolicyRepository(ABC):
    @abstractmethod
    def get_by_category(self, category: ReaderCategory) -> "Optional[BorrowPolicy]":
        ...

    @abstractmethod
    def find_all(self) -> "list[BorrowPolicy]":
        ...

    @abstractmethod
    def save(self, policy: "BorrowPolicy") -> "BorrowPolicy":
        ...
