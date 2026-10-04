"""预约应用服务（UC-014）。

依据：specs/09-design-model.md §3.3（UC-014 详细设计）；specs/14-api-spec.md §2.8。
职责顺序：权限校验 → 数据归属校验 → 加载聚合 → ReservationQueue.enqueue → 单事务持久化。
事务边界：一个方法 = 一个事务（save → commit；异常 rollback 后重抛）。
"""

from __future__ import annotations

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import Role
from src.domain.common.errors import (
    CardNotActiveError,
    EntityNotFoundError,
    ReservationNotAllowed,
)
from src.domain.model import Reservation
from src.domain.repository.borrow_card_repository import BorrowCardRepository
from src.domain.repository.book_title_repository import BookTitleRepository
from src.domain.repository.library_item_repository import LibraryItemRepository
from src.domain.repository.reader_repository import ReaderRepository
from src.domain.repository.reservation_repository import ReservationRepository
from src.domain.service.reservation_queue import ReservationQueue
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.borrow_card_repository import BorrowCardRepositoryImpl
from src.infrastructure.repositories.book_title_repository import BookTitleRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl
from src.infrastructure.repositories.reader_repository import ReaderRepositoryImpl
from src.infrastructure.repositories.reservation_repository import ReservationRepositoryImpl


def _require_role(role: Role, *allowed: Role) -> None:
    if role not in allowed:
        raise PermissionDeniedError("operator role not allowed")


class ReservationService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._reader_repo: ReaderRepository = ReaderRepositoryImpl(session, clock)
        self._card_repo: BorrowCardRepository = BorrowCardRepositoryImpl(session, clock)
        self._title_repo: BookTitleRepository = BookTitleRepositoryImpl(session, clock)
        self._item_repo: LibraryItemRepository = LibraryItemRepositoryImpl(session, clock)
        self._reservation_repo: ReservationRepository = ReservationRepositoryImpl(session, clock)

    def create_reservation(
        self,
        operator_id: int,
        operator_role: Role,
        reader_id: int,
        title_id: int,
    ) -> Reservation:
        """预约创建（UC-014）。"""
        # 1. 权限校验（NFR-003）
        _require_role(operator_role, Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN)

        # 2. 数据归属校验（BR-016）：读者只能为自己预约
        if operator_role == Role.READER and reader_id != operator_id:
            raise PermissionDeniedError(
                "reader can only reserve for themselves",
                details={"reason": "FORBIDDEN_DATA_ACCESS"},
            )

        # 3. 加载 Reader
        reader = self._reader_repo.get_by_id(reader_id)
        if reader is None:
            raise EntityNotFoundError("reader not found")

        # 4. 加载有效借阅证（BR-012）
        card = self._card_repo.find_active_by_reader(reader_id)
        if card is None or not card.is_borrowable():
            raise CardNotActiveError()

        # 5. 加载标题（已删除视为不存在）
        title = self._title_repo.get_by_id(title_id)
        if title is None or title.deleted:
            raise EntityNotFoundError("title not found")

        # 5.1 仅当标题下无 AVAILABLE 副本时才允许预约（BR-008）
        #     注意：book_title_mapper 按 D-修正3 不 eager-load items 集合，
        #     故不可用 title.has_available_item()，须由 Repository 聚合查询判定。
        if self._item_repo.find_available_by_title(title_id):
            raise ReservationNotAllowed(reason="AVAILABLE_EXISTS")

        # 6. 加载该读者有效预约
        reader_active = self._reservation_repo.find_active_by_reader(reader_id)

        # 7. 入队（集中校验 BR-011 + 重复 Q6；可用性已由上一步保证）
        reservation = ReservationQueue.enqueue(title, reader, reader_active, self._clock.now())

        # 8. 单事务持久化
        try:
            saved = self._reservation_repo.save(reservation)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved
