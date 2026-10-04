"""借阅流通应用服务（UC-011 办理借书，FR-011）。

依据：specs/09-design-model.md §2.2 / §3.1 / §4.3 / §6；specs/14-api-spec.md §2.4。
职责顺序：require_role → 加载聚合 → LendingEligibility 校验 → 副本可借校验
→ Loan.create → item.mark_borrowed → 原子事务（try_mark_borrowed 先、loan 后、commit）。
权限校验在应用服务层（BR-016、NFR-003），不在 Controller。
事务边界：一个方法 = 一个事务；异常 rollback 后重抛（BR-015 并发控制）。
"""

from __future__ import annotations

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import ItemStatus, Role
from src.domain.common.errors import (
    BorrowLimitExceeded,
    CardNotActiveError,
    ConcurrencyConflictError,
    ConfigurationError,
    EntityNotFoundError,
    ItemNotAvailable,
    OverdueLoanExists,
)
from src.domain.model import Loan
from src.domain.service import LendingEligibility
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.borrow_policy_repository import BorrowPolicyRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class CirculationService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo = ReaderRepositoryImpl(session, clock)
        self._card_repo = BorrowCardRepositoryImpl(session, clock)
        self._item_repo = LibraryItemRepositoryImpl(session, clock)
        self._loan_repo = LoanRepositoryImpl(session, clock)
        self._policy_repo = BorrowPolicyRepositoryImpl(session, clock)

    def borrow_book(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
        barcode: str,
    ) -> Loan:
        # 1. 权限校验（应用服务层，BR-016 / NFR-003；读者不得自行发起，§7.1 裁决）
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can initiate a borrow"
            )

        # 2. 缺参数按权限不足处理（reader_id 必填）
        if reader_id is None:
            raise PermissionDeniedError("reader_id is required")

        # 3. 加载 Reader（不存在 → EntityNotFoundError）
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        # 4. 加载有效借阅证（无有效证 → CardNotActiveError）
        card = self._card_repo.find_active_by_reader(reader_id)
        if card is None:
            raise CardNotActiveError()

        # 5. 加载副本（不存在或已剔除 → EntityNotFoundError）
        item = self._item_repo.get_by_barcode(barcode)
        if item is None:
            raise EntityNotFoundError(f"item with barcode {barcode} not found")

        # 6. 加载该读者 ACTIVE Loan 列表
        loans = self._loan_repo.find_active_by_reader(reader_id)

        # 7. 加载借阅规则（缺失 → ConfigurationError，RULE_NOT_CONFIGURED）
        policy = self._policy_repo.get_by_category(reader.category)
        if policy is None:
            raise ConfigurationError(
                f"no borrow policy configured for category {reader.category.value}"
            )

        # 8. 资格校验（LendingEligibility 纯函数，返回 result，不抛异常）
        result = LendingEligibility.check(reader, card, loans, policy, self._clock.today())
        if not result.allowed:
            reason = result.reason
            if reason == LendingEligibility.CARD_NOT_ACTIVE:
                raise CardNotActiveError()
            if reason == LendingEligibility.BORROW_LIMIT_EXCEEDED:
                details = result.details or {}
                raise BorrowLimitExceeded(
                    current=details.get("current", 0), limit=details.get("limit", 0)
                )
            if reason == LendingEligibility.OVERDUE_LOAN_EXISTS:
                raise OverdueLoanExists()
            # 兜底（理论上不会到达）
            raise CardNotActiveError()

        # 9. 副本可借（状态非 AVAILABLE → ItemNotAvailable）
        if item.status != ItemStatus.AVAILABLE:
            raise ItemNotAvailable()

        # 10-11. 构造 Loan（due_date = today + policy.loan_days）+ 内存标记副本已借出
        loan = Loan.create(
            reader, item, policy, self._clock.today(), operator_id, operator_role
        )
        item.mark_borrowed()

        # 12. 原子事务（BR-015 并发控制）：
        #     先 try_mark_borrowed（状态条件 UPDATE），若并发已被借出则避免先写 Loan 产生孤儿记录；
        #     成功后再 loan_repo.save，最后统一 commit。
        try:
            updated = self._item_repo.try_mark_borrowed(item.id)
            if not updated:
                raise ConcurrencyConflictError(
                    "item already borrowed by another concurrent request"
                )
            saved_loan = self._loan_repo.save(loan)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved_loan
