"""借阅流通应用服务（UC-011 办理借书，FR-011）。

依据：specs/09-design-model.md §2.2 / §3.1 / §4.3 / §6；specs/14-api-spec.md §2.4。
职责顺序：require_role → 加载聚合 → LendingEligibility 校验 → 副本可借校验
→ Loan.create → item.mark_borrowed → 原子事务（try_mark_borrowed 先、loan 后、commit）。
权限校验在应用服务层（BR-016、NFR-003），不在 Controller。
事务边界：一个方法 = 一个事务；异常 rollback 后重抛（BR-015 并发控制）。
"""

from __future__ import annotations

from typing import Optional

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import FineStatus, ItemStatus, LoanStatus, Role
from src.domain.common.errors import (
    BorrowLimitExceeded,
    BusinessRuleViolation,
    CardNotActiveError,
    ConcurrencyConflictError,
    ConfigurationError,
    EntityNotFoundError,
    ItemNotAvailable,
    OverdueLoanExists,
    ValidationError,
)
from src.domain.model import FineRecord, Loan, Reservation
from src.domain.service import FineCalculator, LendingEligibility, ReservationQueue
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.borrow_policy_repository import BorrowPolicyRepositoryImpl
from src.infrastructure.repositories.book_title_repository import BookTitleRepositoryImpl
from src.infrastructure.repositories.fine_record_repository import FineRecordRepositoryImpl
from src.infrastructure.repositories.fine_rule_repository import FineRuleRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl
from src.infrastructure.repositories.loan_query_repository import LoanQueryRepository
from src.infrastructure.repositories.loan_repository import LoanRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl
from src.infrastructure.repositories.reservation_repository import ReservationRepositoryImpl


class CirculationService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo = ReaderRepositoryImpl(session, clock)
        self._card_repo = BorrowCardRepositoryImpl(session, clock)
        self._item_repo = LibraryItemRepositoryImpl(session, clock)
        self._loan_repo = LoanRepositoryImpl(session, clock)
        self._policy_repo = BorrowPolicyRepositoryImpl(session, clock)
        self._title_repo = BookTitleRepositoryImpl(session, clock)
        self._reservation_repo = ReservationRepositoryImpl(session, clock)
        self._fine_rule_repo = FineRuleRepositoryImpl(session, clock)
        self._fine_record_repo = FineRecordRepositoryImpl(session, clock)
        self._loan_query = LoanQueryRepository(session)

    def borrow_book(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: Optional[int],
        barcode: str,
        card_no: Optional[str] = None,
    ) -> Loan:
        # 1. 权限校验（应用服务层，BR-016 / NFR-003；读者不得自行发起，§7.1 裁决）
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can initiate a borrow"
            )

        # 2. 入参二选一：reader_id 或 card_no（工作台直接扫证号）
        if reader_id is None and not card_no:
            raise ValidationError("either reader_id or card_no is required")
        if reader_id is not None and card_no:
            raise ValidationError("provide only one of reader_id / card_no")
        if card_no:
            card = self._card_repo.find_by_card_no(card_no)
            if card is None:
                raise EntityNotFoundError(f"card {card_no} not found")
            reader_id = card.reader_id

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

    def return_book(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
        loan_id: int,
    ) -> "tuple[Loan, Optional[FineRecord], Optional[Reservation], ItemStatus]":
        """办理还书（UC-012）。

        同事务：加载 Loan → 归还（return_item）→ 逾期罚款（FineCalculator）→
        副本归还上架（mark_available）→ 到书分配（ReservationQueue.allocate） → commit。
        借阅证挂失/冻结/注销仍允许归还（BR-012）。返回 (loan, fine_record, allocated, item.status)。
        """
        # 1. 权限校验（应用服务层，BR-016 / NFR-003）
        if operator_role not in (Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only LIBRARIAN or SYSTEM_ADMIN can process a return"
            )

        # 2. 加载 Loan（不存在 → EntityNotFoundError）
        loan = self._loan_repo.get_by_id(loan_id)
        if loan is None:
            raise EntityNotFoundError(f"loan {loan_id} not found")

        # 3. 已归还 → 业务规则冲突（LOAN_ALREADY_RETURNED）
        if loan.status == LoanStatus.RETURNED:
            raise BusinessRuleViolation(
                "loan already returned", details={"reason": "LOAN_ALREADY_RETURNED"}
            )

        # 4. 加载副本（不存在或已剔除 → EntityNotFoundError）
        item = self._item_repo.get_by_id(loan.item_id)
        if item is None:
            raise EntityNotFoundError(f"item {loan.item_id} not found")

        # 5. 数据归属校验：loan.reader_id 必须与请求 reader_id 一致
        if loan.reader_id != reader_id:
            raise PermissionDeniedError("loan does not belong to the given reader")

        # 6. 归还（借阅证状态不参与校验，BR-012）；operator 仅作非 None 校验，
        #    还书经办人不落库，Loan 的 operator_id/operator_role 保持借书时经办人不变。
        today = self._clock.today()
        loan.return_item(today, operator_id)

        # 7. 逾期罚款（days > 0 才计算）
        fine_record: Optional[FineRecord] = None
        days = loan.overdue_days(today)
        if days > 0:
            rule = self._fine_rule_repo.get_by_item_type(item.item_type())
            if rule is None:
                raise ConfigurationError(
                    f"no fine rule configured for item_type {item.item_type().value}"
                )
            amount = FineCalculator.calculate(loan, today, rule)
            if amount is not None:
                fine_record = FineRecord(
                    id=None,
                    loan_id=loan.id,
                    reader_id=loan.reader_id,
                    item_type=item.item_type(),
                    overdue_days=days,
                    daily_rate=rule.daily_rate,
                    amount=amount,
                    status=FineStatus.UNPAID,
                    created_at=today,
                )

        # 8. 副本归还上架（BORROWED → AVAILABLE）。
        #    注：allocate 内部 mark_reserved 要求 AVAILABLE，而归还时 item 为 BORROWED，
        #    故必须先 mark_available 再 allocate（状态机前置修正，不改变业务规则）。
        item.mark_available()
        now = self._clock.now()
        allocated: Optional[Reservation] = None
        title = self._title_repo.get_by_id(item.title_id)
        if title is not None:
            reservations = self._reservation_repo.find_active_by_title(item.title_id)
            allocated = ReservationQueue.allocate(title, reservations, item, now)
        # allocated 为 None → 副本保持 AVAILABLE；非 None → allocate 已 mark_reserved

        # 9. 单事务（异常 rollback）
        try:
            self._loan_repo.save(loan)
            if fine_record is not None:
                # 保存后回填 id（ReturnResult 需要 fine_id）
                fine_record = self._fine_record_repo.save(fine_record)
            if allocated is not None:
                self._reservation_repo.save(allocated)
            self._item_repo.save(item)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

        return loan, fine_record, allocated, item.status

    def list_loans(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: Optional[int],
    ) -> "list[tuple[Loan, str, Optional[FineRecord]]]":
        """查询借阅信息（UC-013，FR-013）。

        只读：加载读者全部 Loan（含在借与已归还历史）→ 逐条关联 FineRecord 与
        LibraryItem.barcode。不写事务、无 commit。
        权限与归属：
          - require_role(READER | LIBRARIAN | SYSTEM_ADMIN)
          - READER：reader_id 为空取自身；非空且 != 自身 → PermissionDeniedError
          - LIBRARIAN / SYSTEM_ADMIN：reader_id 必填，否则 ValidationError(400)
        """
        if operator_role not in (Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError(
                "only READER, LIBRARIAN or SYSTEM_ADMIN can query loans"
            )

        # 数据归属
        if operator_role == Role.READER:
            if reader_id is None:
                reader_id = operator_id
            elif reader_id != operator_id:
                raise PermissionDeniedError("cannot query loans of another reader")
        else:  # LIBRARIAN / SYSTEM_ADMIN：reader_id 必填
            if reader_id is None:
                raise ValidationError(
                    "reader_id is required for librarian/admin query",
                    details={"reason": "READER_ID_REQUIRED"},
                )

        # 加载 Reader（不存在 → EntityNotFoundError → 404）
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        # 全部 Loan（含历史）
        loans = self._loan_repo.find_by_reader(reader_id)

        result: "list[tuple[Loan, str, Optional[FineRecord]]]" = []
        for loan in loans:
            fine_record = self._fine_record_repo.find_by_loan(loan.id)
            item = self._item_repo.get_by_id(loan.item_id)
            barcode = str(item.barcode) if item is not None else ""
            result.append((loan, barcode, fine_record))
        return result

    # ------------------------------------------------------------------ 查询（T16）
    def search_loans(
        self,
        operator_id: int,
        operator_role: Role,
        *,
        reader_id: Optional[int] = None,
        card_no: Optional[str] = None,
        barcode: Optional[str] = None,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        overdue_only: bool = False,
        borrowed_from=None,
        borrowed_to=None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        """借阅全量查询（UC-013 / T16）：馆员可查全馆，读者强制只看本人。"""
        if operator_role not in (Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("role not allowed to query loans")

        if status and status.upper() not in ("ACTIVE", "RETURNED"):
            raise ValidationError("status must be ACTIVE or RETURNED")

        if operator_role == Role.READER:
            # 读者只能查本人：显式指定他人 → 403；证号必须属于本人
            if reader_id is not None and reader_id != operator_id:
                raise PermissionDeniedError("cannot query loans of another reader")
            if card_no:
                card = self._card_repo.find_by_card_no(card_no)
                if card is None or card.reader_id != operator_id:
                    raise PermissionDeniedError("cannot query loans of another reader")
            reader_id = operator_id
            card_no = None
        else:
            # 馆员/管理员：指定读者/证号时先校验存在性（不存在 → 404）
            if card_no:
                card = self._card_repo.find_by_card_no(card_no)
                if card is None:
                    raise EntityNotFoundError(f"card {card_no} not found")
                if reader_id is not None and reader_id != card.reader_id:
                    raise ValidationError("reader_id does not match card_no")
                reader_id = card.reader_id
            if reader_id is not None and self._reader_repo.get_by_id(reader_id) is None:
                raise EntityNotFoundError(f"reader {reader_id} not found")

        return self._loan_query.search(
            reader_id=reader_id,
            card_no=card_no,
            barcode=barcode,
            keyword=keyword,
            status=status,
            overdue_only=overdue_only,
            borrowed_from=borrowed_from,
            borrowed_to=borrowed_to,
            page=page,
            size=size,
            today=self._clock.today(),
        )

    def get_loan(self, operator_id: int, operator_role: Role, loan_id: int) -> dict:
        if operator_role not in (Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN):
            raise PermissionDeniedError("role not allowed to query loans")
        row = self._loan_query.get(loan_id, today=self._clock.today())
        if row is None:
            raise EntityNotFoundError(f"loan {loan_id} not found")
        if operator_role == Role.READER and row["reader_id"] != operator_id:
            raise PermissionDeniedError("cannot query loans of another reader")
        return row
