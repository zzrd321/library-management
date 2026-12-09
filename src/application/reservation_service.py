"""预约应用服务（UC-014）。

依据：specs/09-design-model.md §3.3（UC-014 详细设计）；specs/14-api-spec.md §2.8。
职责顺序：权限校验 → 数据归属校验 → 加载聚合 → ReservationQueue.enqueue → 单事务持久化。
事务边界：一个方法 = 一个事务（save → commit；异常 rollback 后重抛）。
"""

from __future__ import annotations

from typing import Optional

from src.application.errors import PermissionDeniedError
from src.domain.common.enums import ReservationStatus, Role
from src.domain.common.errors import (
    CardNotActiveError,
    EntityNotFoundError,
    ReservationNotAllowed,
    ValidationError,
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
from src.infrastructure.repositories.reservation_query_repository import (
    ReservationQueryRepository,
)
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
        self._query = ReservationQueryRepository(session)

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

    # ------------------------------------------------------------------ 查询（T17）
    def search(
        self,
        operator_id: int,
        operator_role: Role,
        *,
        reader_id: Optional[int] = None,
        title_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        _require_role(operator_role, Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN)
        if operator_role is Role.READER:
            if reader_id is not None and reader_id != operator_id:
                raise PermissionDeniedError("reader can only view their own reservations")
            reader_id = operator_id
        return self._query.search(
            reader_id=reader_id,
            title_id=title_id,
            status=self._status_value(status),
            keyword=keyword,
            page=page,
            size=size,
        )

    def my_reservations(
        self,
        operator_id: int,
        operator_role: Role,
        *,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        if operator_role is not Role.READER:
            raise PermissionDeniedError("only READER can use /reservations/me")
        return self.search(
            operator_id,
            operator_role,
            reader_id=operator_id,
            status=status,
            page=page,
            size=size,
        )

    def get(self, operator_id: int, operator_role: Role, reservation_id: int) -> dict:
        _require_role(operator_role, Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN)
        row = self._query.get(reservation_id)
        if row is None:
            raise EntityNotFoundError(f"reservation {reservation_id} not found")
        if operator_role is Role.READER and row["reader_id"] != operator_id:
            raise PermissionDeniedError("cannot view another reader's reservation")
        return row

    # ------------------------------------------------------------------ 取消（T17）
    def cancel(self, operator_id: int, operator_role: Role, reservation_id: int) -> dict:
        _require_role(operator_role, Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN)
        reservation = self._reservation_repo.get_by_id(reservation_id)
        if reservation is None:
            raise EntityNotFoundError(f"reservation {reservation_id} not found")
        if operator_role is Role.READER and reservation.reader_id != operator_id:
            raise PermissionDeniedError("cannot cancel another reader's reservation")
        if reservation.status not in (
            ReservationStatus.WAITING,
            ReservationStatus.READY,
        ):
            raise ValidationError("only WAITING/READY reservation can be cancelled")

        reservation.cancel("USER_CANCEL")
        try:
            self._reservation_repo.save(reservation)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        detail = self._query.get(reservation_id)
        if detail is None:  # pragma: no cover - 刚写入必然存在
            raise EntityNotFoundError(f"reservation {reservation_id} not found")
        return detail

    # ------------------------------------------------------------------ 过期释放（T17）
    def release_expired(self, operator_role: Role) -> int:
        """管理端「立即释放过期预约」：READY 超时 → CANCELLED，并顺延下一位。"""
        _require_role(operator_role, Role.SYSTEM_ADMIN)
        now = self._clock.now()
        expired_ids = self._query.ready_expired_ids(now)
        if not expired_ids:
            return 0

        title_ids = set()
        for reservation_id in expired_ids:
            reservation = self._reservation_repo.get_by_id(reservation_id)
            if reservation is not None:
                title_ids.add(reservation.title_id)

        released = 0
        try:
            for title_id in title_ids:
                title = self._title_repo.get_by_id(title_id)
                if title is None:
                    continue
                reservations = self._reservation_repo.find_active_by_title(title_id)
                expired = ReservationQueue.release_expired(title, reservations, now)
                for reservation in reservations:
                    self._reservation_repo.save(reservation)
                released += len(expired)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return released

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _status_value(status: Optional[str]) -> Optional[str]:
        if not status:
            return None
        try:
            return ReservationStatus(status).value
        except ValueError:
            raise ValidationError("reservation status is not a valid enum value")
