"""FineRuleRepository 抽象接口（领域层定义，基础设施层实现）。

注：FineRule 实体由 T-05 实现，此处仅声明接口；返回类型用 TYPE_CHECKING 前向引用，
避免本任务 import 尚未存在的 src.domain.policy 包。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

from src.domain.common.enums import ItemType

if TYPE_CHECKING:
    from src.domain.policy.fine_rule import FineRule


class FineRuleRepository(ABC):
    @abstractmethod
    def get_by_item_type(self, item_type: ItemType) -> "Optional[FineRule]":
        ...

    @abstractmethod
    def find_all(self) -> "list[FineRule]":
        ...

    @abstractmethod
    def save(self, rule: "FineRule") -> "FineRule":
        ...
