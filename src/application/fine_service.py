"""罚款应用服务（FR-015：查询未缴 + UC-015 手动结算 calculate）。

依据：specs/09-design-model.md §3.8（UC-015 独立启动）、§4.2（FineService）；
specs/14-api-spec.md §2.6。
- list_unpaid：只读场景，无事务、无 commit。
- calculate：写事务（手动结算罚款），保存后 commit；异常 rollback 后重抛。
权限校验在应用服务层（BR-016 / NFR-003）。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import FineStatus, LoanStatus, Role
from src.domain.common.errors import (
    BusinessRuleViolation,
    ConfigurationError,
    EntityNotFoundError,
    ValidationError,
)
from src.domain.common.money import Money
from src.domain.model import FineRecord, Loan
from src.domain.service.fine_calculator import FineCalculator
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.fine_record_repository import (
    FineRecordRepositoryImpl,
)
from src.infrastructure.repositories.fine_query_repository import FineQueryRepository
from src.infrastructure.repositories.fine_rule_repository import (
    FineRuleRepositoryImpl,
)
from src.infrastructure.repositories.library_item_repository import (
    LibraryItemRepositoryImpl,
)
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class FineService:
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._fine_record_repo = FineRecordRepositoryImpl(session, clock)
        self._reader_repo = ReaderRepositoryImpl(session, clock)
        self._loan_repo = LoanRepositoryImpl(session, clock)
        self._item_repo = LibraryItemRepositoryImpl(session, clock)
        self._fine_rule_repo = FineRuleRepositoryImpl(session, clock)
        self._query = FineQueryRepository(session)

    def list_unpaid(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
    ) -> List[FineRecord]:
        """查询未缴罚款（FR-015 查询部分）。

        1. require_role(LIBRARIAN | SYSTEM_ADMIN)
        2. 加载 Reader（不存在 → EntityNotFoundError → 404）
        3. 返回 find_unpaid_by_reader(reader_id)
        只读，无 commit。
        """
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can query fines"
            )

        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        return self._fine_record_repo.find_unpaid_by_reader(reader_id)

    def calculate(
        self,
        operator_id: int,
        operator_role: Role,
        loan_id: int,
    ) -> "Optional[FineRecord]":
        """手动结算罚款（UC-015 独立启动，FR-015）。

        1. require_role(LIBRARIAN | SYSTEM_ADMIN)
        2. 加载 Loan（不存在 → EntityNotFoundError → 404）
        3. 未归还 → BusinessRuleViolation(reason=LOAN_NOT_RETURNED) → 409
        4. 幂等：find_by_loan 已存在 → 直接返回（不重复生成）
        5. 加载副本取 item_type → 取 FineRule（缺 → ConfigurationError）
        6. FineCalculator.calculate(loan, loan.returned_at, rule)；
           None（未超期）→ 返回 None（Controller 回 204）
        7. 否则生成 FineRecord(UNPAID) 并 commit 返回。
        """
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can calculate fines"
            )

        loan = self._loan_repo.get_by_id(loan_id)
        if loan is None:
            raise EntityNotFoundError(f"loan {loan_id} not found")

        if loan.status != LoanStatus.RETURNED:
            raise BusinessRuleViolation(
                "cannot calculate fine for not-yet-returned loan",
                details={"reason": "LOAN_NOT_RETURNED"},
            )

        existing = self._fine_record_repo.find_by_loan(loan_id)
        if existing is not None:
            return existing

        item = self._item_repo.get_by_id(loan.item_id)
        if item is None:
            raise EntityNotFoundError(f"item {loan.item_id} not found")
        item_type = item.item_type()

        rule = self._fine_rule_repo.get_by_item_type(item_type)
        if rule is None:
            raise ConfigurationError(
                f"no fine rule configured for item_type {item_type.value}"
            )

        amount = FineCalculator.calculate(loan, loan.returned_at, rule)
        if amount is None:
            return None

        fine_record = FineRecord(
            id=None,
            loan_id=loan.id,
            reader_id=loan.reader_id,
            item_type=item_type,
            overdue_days=loan.overdue_days(loan.returned_at),
            daily_rate=rule.daily_rate,
            amount=amount,
            status=FineStatus.UNPAID,
            created_at=None,
        )
        try:
            saved = self._fine_record_repo.save(fine_record)
            self._session.commit()
            return saved
        except Exception:
            self._session.rollback()
            raise

    # ------------------------------------------------------------------ 全量查询 / 缴纳（T18）
    def search(
        self,
        operator_id: int,
        operator_role: Role,
        *,
        reader_id: Optional[int] = None,
        card_no: Optional[str] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        date_from=None,
        date_to=None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("only LIBRARIAN or SYSTEM_ADMIN can query fines")
        if status and status.upper() not in ("UNPAID", "PAID"):
            raise ValidationError("status must be UNPAID or PAID")

        if reader_id is not None and self._reader_repo.get_by_id(reader_id) is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        return self._query.search(
            reader_id=reader_id,
            card_no=card_no,
            status=status.upper() if status else None,
            keyword=keyword,
            date_from=date_from,
            date_to=date_to,
            page=page,
            size=size,
        )

    def my_fines(
        self,
        operator_id: int,
        operator_role: Role,
        *,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        if operator_role is not Role.READER:
            raise PermissionDeniedError("only READER can use /fines/me")
        status_value = None
        if status:
            if status.upper() not in ("UNPAID", "PAID"):
                raise ValidationError("status must be UNPAID or PAID")
            status_value = status.upper()
        return self._query.search(
            reader_id=operator_id,
            status=status_value,
            page=page,
            size=size,
        )

    def summary(self, operator_role: Role) -> dict:
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("only LIBRARIAN or SYSTEM_ADMIN can view fine summary")
        return self._query.summary(self._clock.now())

    def get_by_id(self, operator_role: Role, fine_id: int) -> dict:
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("only LIBRARIAN or SYSTEM_ADMIN can view fines")
        row = self._query.get(fine_id)
        if row is None:
            raise EntityNotFoundError(f"fine {fine_id} not found")
        return row

    def pay(self, operator_role: Role, fine_id: int) -> dict:
        """缴纳罚款：UNPAID → PAID + paid_at；已缴再缴 → 409。"""
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("only LIBRARIAN or SYSTEM_ADMIN can pay fines")

        record = self._fine_record_repo.get_by_id(fine_id)
        if record is None:
            raise EntityNotFoundError(f"fine {fine_id} not found")
        if not record.is_unpaid():
            raise BusinessRuleViolation(
                "fine already paid", details={"reason": "ALREADY_PAID"}
            )

        record.mark_paid(self._clock.now())
        try:
            self._fine_record_repo.save(record)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

        detail = self._query.get(fine_id)
        if detail is None:  # pragma: no cover - 刚更新必然存在
            raise EntityNotFoundError(f"fine {fine_id} not found")
        return detail
