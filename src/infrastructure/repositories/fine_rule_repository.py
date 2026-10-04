"""FineRuleRepository 实现（占位）。

依据：T-03b 计划 E.9。FineRule 领域实体由 T-05 实现，fine_rule_mapper 亦延后至 T-05。
本任务仅保证模块可 import：构造签名与抽象接口一致（session, clock），
未实现方法统一抛 NotImplementedError，并在文件头注明落地计划，避免因未实现而 ImportError。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from src.domain.common.enums import ItemType
from src.domain.repository.fine_rule_repository import FineRuleRepository
from src.infrastructure.clock import Clock

if TYPE_CHECKING:
    from src.domain.policy.fine_rule import FineRule


class FineRuleRepositoryImpl(FineRuleRepository):
    """FineRuleRepository 实现将在 T-05 与 FineRule 实体一并落地。"""

    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_item_type(self, item_type: ItemType) -> "Optional[FineRule]":
        raise NotImplementedError(
            "FineRuleRepository.get_by_item_type 将在 T-05 与 FineRule 实体一并实现"
        )

    def find_all(self) -> "List[FineRule]":
        raise NotImplementedError(
            "FineRuleRepository.find_all 将在 T-05 与 FineRule 实体一并实现"
        )

    def save(self, rule: "FineRule") -> "FineRule":
        raise NotImplementedError(
            "FineRuleRepository.save 将在 T-05 与 FineRule 实体一并实现"
        )
