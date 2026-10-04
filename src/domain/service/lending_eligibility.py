"""借书资格领域服务（纯函数，不依赖 Repository / Session / Clock）。

依据：specs/09-design-model.md §4.5（LendingEligibility）；BR-002、BR-005、BR-012。
集中三项借书前置校验（借阅证可借、额度未超、无超期未还），便于借书前预览资格，
也避免散落在 CirculationService 中。

设计要点（关键约束【A】）：
- ``check`` 是**纯函数**：仅接收领域对象与 ``today``，返回 ``EligibilityResult``，
  自身**不抛异常**；由调用方（应用服务层）根据 ``reason`` 转成具体领域异常。
- ``reason`` 常量与领域异常 ``details["reason"]`` 保持一致，便于上层映射与
  error_handlers 统一响应体。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from src.domain.model import BorrowCard, Loan, Reader
from src.domain.policy.borrow_policy import BorrowPolicy


@dataclass
class EligibilityResult:
    allowed: bool
    reason: Optional[str] = None
    details: Optional[dict] = None


class LendingEligibility:
    # 与领域异常 details["reason"] 保持一致的常量
    CARD_NOT_ACTIVE = "CARD_NOT_ACTIVE"
    BORROW_LIMIT_EXCEEDED = "BORROW_LIMIT_EXCEEDED"
    OVERDUE_LOAN_EXISTS = "OVERDUE_LOAN_EXISTS"

    @staticmethod
    def check(
        reader: Reader,
        card: BorrowCard,
        loans: list[Loan],
        policy: BorrowPolicy,
        today: date,
    ) -> EligibilityResult:
        """借书资格校验（BR-002、BR-005、BR-012）。

        任意一项不通过返回 ``EligibilityResult(allowed=False, reason, details)``；
        全部通过返回 ``EligibilityResult(allowed=True)``。
        """
        # 1. 借阅证可借（仅 ACTIVE 可借，BR-012）
        if not card.is_borrowable():
            return EligibilityResult(allowed=False, reason=LendingEligibility.CARD_NOT_ACTIVE)

        # 2. 额度未超（BR-002）
        current = reader.current_loan_count(loans)
        if not policy.within_limit(current):
            return EligibilityResult(
                allowed=False,
                reason=LendingEligibility.BORROW_LIMIT_EXCEEDED,
                details={"current": current, "limit": policy.max_books},
            )

        # 3. 无超期未还（BR-005）
        if reader.has_overdue(loans, today):
            return EligibilityResult(allowed=False, reason=LendingEligibility.OVERDUE_LOAN_EXISTS)

        return EligibilityResult(allowed=True)
