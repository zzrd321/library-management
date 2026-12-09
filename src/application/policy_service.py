"""规则维护应用服务（UC-016，FR-015/FR-016）。

依据：specs/09-design-model.md §4.2（PolicyService）；specs/03-use-cases.md UC-016；
specs/14-api-spec.md §2.11。权限校验在应用服务层（BR-016 / NFR-003）。
两项规则维护均为「写事务」：保存后 commit；异常 rollback 后重抛。
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import ItemType, ReaderCategory, Role
from src.domain.common.errors import ValidationError
from src.domain.common.money import Money
from src.domain.policy.borrow_policy import BorrowPolicy
from src.domain.policy.fine_rule import FineRule
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_policy_repository import (
    BorrowPolicyRepositoryImpl,
)
from src.infrastructure.repositories.fine_rule_repository import (
    FineRuleRepositoryImpl,
)


class PolicyService:
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._policy_repo = BorrowPolicyRepositoryImpl(session, clock)
        self._fine_rule_repo = FineRuleRepositoryImpl(session, clock)

    def save_borrow_policy(
        self,
        operator_id: int,
        operator_role: Role,
        category: ReaderCategory,
        max_books: int,
        loan_days: int,
    ) -> BorrowPolicy:
        """维护借阅规则（UC-016）。

        1. require_role(SYSTEM_ADMIN)
        2. 参数校验：max_books > 0、loan_days > 0（否则 ValidationError）
        3. 加载/构造 BorrowPolicy（repo.save 内部按 category 做 upsert）
        4. 事务：save + commit
        """
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can maintain borrow policy")

        if max_books <= 0 or loan_days <= 0:
            raise ValidationError("max_books and loan_days must be positive integers")

        policy = BorrowPolicy(category, max_books, loan_days)
        try:
            saved = self._policy_repo.save(policy)
            self._session.commit()
            return saved
        except Exception:
            self._session.rollback()
            raise

    def save_fine_rule(
        self,
        operator_id: int,
        operator_role: Role,
        item_type: ItemType,
        daily_rate_cents: int,
        cap_cents: int,
    ) -> FineRule:
        """维护罚款规则（UC-016）。

        1. require_role(SYSTEM_ADMIN)
        2. 参数校验：daily_rate_cents >= 0、cap_cents > 0（否则 ValidationError）
        3. 构造 FineRule（金额以分计，Service 层只收 cents）
        4. 事务：save + commit
        """
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can maintain fine rule")

        if daily_rate_cents < 0:
            raise ValidationError("daily_rate_cents must be >= 0")
        if cap_cents <= 0:
            raise ValidationError("cap_cents must be > 0")

        rule = FineRule(item_type, Money(daily_rate_cents), Money(cap_cents))
        try:
            saved = self._fine_rule_repo.save(rule)
            self._session.commit()
            return saved
        except Exception:
            self._session.rollback()
            raise

    # ------------------------------------------------------------------ 查询（T19）
    def list_borrow_policies(self, operator_role: Role) -> list[BorrowPolicy]:
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can view borrow policies")
        return self._policy_repo.find_all()

    def list_fine_rules(self, operator_role: Role) -> list[FineRule]:
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can view fine rules")
        return self._fine_rule_repo.find_all()
