"""借阅证办理应用服务（UC-002）。

依据：specs/09-design-model.md §2.2 / §3.5（UC-002）；specs/14-api-spec.md §2.2。
职责顺序：require_role(SYSTEM_ADMIN) → 加载 Reader → 无有效证判定 → 生成 card_no
→ BorrowCard.issue(ACTIVE) → 持久化 → 返回实体。
事务边界：一个方法 = 一个事务（with session.begin()）。
"""

from __future__ import annotations

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import CardStatus, Role
from src.domain.common.errors import BusinessRuleViolation, EntityNotFoundError
from src.domain.model import BorrowCard, Reader
from src.domain.repository.borrow_card_repository import BorrowCardRepository
from src.domain.repository.reader_repository import ReaderRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl


class CardService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo: ReaderRepository = ReaderRepositoryImpl(session, clock)
        self._card_repo: BorrowCardRepository = BorrowCardRepositoryImpl(session, clock)

    def issue_card(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
    ) -> BorrowCard:
        # 1. 权限校验（应用服务层须独立校验，NFR-003）
        if operator_role != Role.SYSTEM_ADMIN:
            raise PermissionDeniedError("only SYSTEM_ADMIN can issue a borrow card")

        # 2. 加载读者（逻辑删除的读者视为不存在）
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError(f"reader {reader_id} not found")

        # 3. 读者至多持有一张有效证（BR-001，uq_cards_active_reader 兜底）
        existing = self._card_repo.find_active_by_reader(reader_id)
        if existing is not None:
            raise BusinessRuleViolation(
                "reader already holds an active borrow card",
                details={"reason": "ACTIVE_CARD_EXISTS"},
            )

        # 4. 生成全局唯一 card_no（格式 CARD + 4 位年份 + 6 位序号，序号用 reader_id）
        card_no = self._generate_card_no(reader_id)

        # 5. 经领域实体置 ACTIVE（状态机封装于实体内）
        card = BorrowCard(
            id=None,
            reader_id=reader_id,
            card_no="",  # 由 issue 填充
            issued_at=self._clock.today(),
        )
        card.issue(card_no)

        # 6. 单事务持久化（_base.persist 仅 flush；此处显式 commit，
        #    不使用 with session.begin()：persist 的 flush 已触发 Session 自动开启事务，
        #    再套 begin() 会抛 InvalidRequestError "A transaction is already begun"）。
        try:
            saved = self._card_repo.save(card)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved

    def _generate_card_no(self, reader_id: int) -> str:
        """CARD + 4 位年份 + 6 位序号（共 14 字符，如 CARD2026000001）。

        reader_id 天然唯一（BR-001 保证同一读者一张有效证）；注销后重办可能复用
        base，故对冲突序号追加 "-N" 后缀重试（find_by_card_no 现存行判定）。
        """
        base = f"CARD{self._clock.today().year}{reader_id:06d}"
        card_no = base
        suffix = 0
        while self._card_repo.find_by_card_no(card_no) is not None:
            suffix += 1
            card_no = f"{base}-{suffix}"
        return card_no
