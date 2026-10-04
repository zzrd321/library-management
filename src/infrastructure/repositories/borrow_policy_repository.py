"""BorrowPolicyRepository 实现（占位）。

依据：T-03b 计划 E.8。BorrowPolicy 领域实体由 T-04 实现，borrow_policy_mapper 亦延后至 T-04。
本任务仅保证模块可 import：构造签名与抽象接口一致（session, clock），
未实现方法统一抛 NotImplementedError，并在文件头注明落地计划，避免因未实现而 ImportError。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from src.domain.common.enums import ReaderCategory
from src.domain.repository.borrow_policy_repository import BorrowPolicyRepository
from src.infrastructure.clock import Clock

if TYPE_CHECKING:
    from src.domain.policy.borrow_policy import BorrowPolicy


class BorrowPolicyRepositoryImpl(BorrowPolicyRepository):
    """BorrowPolicyRepository 实现将在 T-04 与 BorrowPolicy 实体一并落地。"""

    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_category(self, category: ReaderCategory) -> "Optional[BorrowPolicy]":
        raise NotImplementedError(
            "BorrowPolicyRepository.get_by_category 将在 T-04 与 BorrowPolicy 实体一并实现"
        )

    def find_all(self) -> "List[BorrowPolicy]":
        raise NotImplementedError(
            "BorrowPolicyRepository.find_all 将在 T-04 与 BorrowPolicy 实体一并实现"
        )

    def save(self, policy: "BorrowPolicy") -> "BorrowPolicy":
        raise NotImplementedError(
            "BorrowPolicyRepository.save 将在 T-04 与 BorrowPolicy 实体一并实现"
        )
