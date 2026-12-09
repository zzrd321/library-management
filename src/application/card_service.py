"""借阅证应用服务（UC-002 办理 + T14 列表/状态变更/补办/注销）。

依据：`docs/api/T10-接口契约-v1.md` §5.2；`docs/team/D-D1-接口适配层草案.md` §3（cards）。

要点：
- 全部写操作仅 SYSTEM_ADMIN；
- 「注销」只置 ``status=CANCELLED``、**不动 deleted**：库表生成列
  ``active_reader_id`` 仅在 ``deleted=0 AND status<>'CANCELLED'`` 时有值，
  因此注销后同一读者可立即重办（BR-001 / UC-002 2a）；
- 补办 = 旧证置 CANCELLED + 生成新证，同一事务提交；
- 状态机在 ``BorrowCard`` 实体内，服务只做编排与事务。
"""

from __future__ import annotations

from typing import Optional

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import CardStatus, Role
from src.domain.common.errors import BusinessRuleViolation, EntityNotFoundError, ValidationError
from src.domain.model import BorrowCard
from src.domain.repository.borrow_card_repository import BorrowCardRepository
from src.domain.repository.reader_repository import ReaderRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.card_query_repository import CardQueryRepository
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class CardService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo: ReaderRepository = ReaderRepositoryImpl(session, clock)
        self._card_repo: BorrowCardRepository = BorrowCardRepositoryImpl(session, clock)
        self._query = CardQueryRepository(session)

    # ------------------------------------------------------------------ 办理
    def issue_card(self, operator_id: int, operator_role: Role, reader_id: int) -> dict:
        self._require_admin(operator_role)

        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        if self._card_repo.find_active_by_reader(reader_id) is not None:
            raise BusinessRuleViolation(
                "reader already holds an active borrow card",
                details={"reason": "ACTIVE_CARD_EXISTS"},
            )

        card = BorrowCard(
            id=None,
            reader_id=reader_id,
            card_no="",  # 由 issue 填充
            issued_at=self._clock.today(),
        )
        card.issue(self._generate_card_no(reader_id))
        saved = self._write(lambda: self._card_repo.save(card))
        return self._detail(saved.id)

    # ------------------------------------------------------------------ 查询
    def search(
        self,
        operator_role: Role,
        *,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        reader_no: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        self._require_admin(operator_role)
        return self._query.search(
            keyword=keyword,
            status=self._status_value(status),
            reader_no=reader_no,
            page=page,
            size=size,
        )

    # ------------------------------------------------------------------ 状态变更
    def update_status(
        self, operator_role: Role, card_id: int, status: str
    ) -> dict:
        """挂失 / 冻结 / 恢复（CANCELLED 只能走 DELETE）。"""
        self._require_admin(operator_role)
        card = self._card_repo.get_by_id(card_id)
        if card is None:
            raise EntityNotFoundError(f"card {card_id} not found")

        target = self._status_value(status)
        today = self._clock.today()

        if target == CardStatus.CANCELLED.value:
            raise ValidationError("use DELETE /cards/{card_id} to cancel a card")
        if target == CardStatus.ACTIVE.value:
            if card.status is not CardStatus.ACTIVE:
                card.restore(today)
        elif target == CardStatus.LOST.value:
            card.report_lost(today)
        elif target == CardStatus.FROZEN.value:
            card.freeze(today)

        self._write(lambda: self._card_repo.save(card))
        return self._detail(card_id)

    # ------------------------------------------------------------------ 补办
    def reissue(self, operator_role: Role, card_id: int) -> dict:
        """补办：旧证置 CANCELLED，生成新证（同一事务）。"""
        self._require_admin(operator_role)
        old = self._card_repo.get_by_id(card_id)
        if old is None:
            raise EntityNotFoundError(f"card {card_id} not found")

        today = self._clock.today()

        def _reissue() -> BorrowCard:
            if old.status is not CardStatus.CANCELLED:
                old.cancel(today)
                self._card_repo.save(old)
            if self._card_repo.find_active_by_reader(old.reader_id) is not None:
                raise BusinessRuleViolation(
                    "reader already holds an active borrow card",
                    details={"reason": "ACTIVE_CARD_EXISTS"},
                )
            new_card = BorrowCard(
                id=None,
                reader_id=old.reader_id,
                card_no="",
                issued_at=today,
            )
            new_card.issue(self._generate_card_no(old.reader_id))
            return self._card_repo.save(new_card)

        saved = self._write(_reissue)
        return self._detail(saved.id)

    # ------------------------------------------------------------------ 注销
    def cancel(self, operator_role: Role, card_id: int) -> None:
        """注销：置 CANCELLED（保留 deleted=0，允许重办）。"""
        self._require_admin(operator_role)
        card = self._card_repo.get_by_id(card_id)
        if card is None:
            raise EntityNotFoundError(f"card {card_id} not found")

        card.cancel(self._clock.today())
        self._write(lambda: self._card_repo.save(card))

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _require_admin(operator_role: Role) -> None:
        if operator_role is not Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can manage borrow cards")

    @staticmethod
    def _status_value(status: Optional[str]) -> Optional[str]:
        if not status:
            return None
        try:
            return CardStatus(status).value
        except ValueError:
            raise ValidationError("card status is not a valid enum value")

    def _detail(self, card_id: int) -> dict:
        row = self._query.get(card_id)
        if row is None:
            raise EntityNotFoundError(f"card {card_id} not found")
        return row

    def _write(self, action):
        """执行写操作并提交；异常回滚后重抛。"""
        try:
            result = action()
            self._session.commit()
            return result
        except Exception:
            self._session.rollback()
            raise

    def _generate_card_no(self, reader_id: int) -> str:
        """CARD + 4 位年份 + 6 位序号（如 CARD2026000001）；冲突时追加 "-N"。

        注销证保留 ``deleted=0``，其 ``alive_card_no`` 仍占用原证号，
        因此重办/补办会命中下划线后缀分支。
        """
        base = f"CARD{self._clock.today().year}{reader_id:06d}"
        card_no = base
        suffix = 0
        while self._card_repo.find_by_card_no(card_no) is not None:
            suffix += 1
            card_no = f"{base}-{suffix}"
        return card_no
