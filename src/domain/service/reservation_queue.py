"""预约队列领域服务（纯函数，BR-008~BR-011、BR-009、BR-010）。

依据：specs/09-design-model.md §4.5（ReservationQueue 职责）；specs/03-use-cases.md UC-014。
不持有任何外部依赖（仓储 / 会话 / 时钟）；所有聚合由调用方加载后传入。
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from src.domain.common.enums import ReservationStatus
from src.domain.common.errors import ReservationNotAllowed
from src.domain.model import BookTitle, LibraryItem, Reader, Reservation


class ReservationQueue:
    """预约排队与到书分配的纯领域服务（集中 UC-014 前置校验）。

    不持有任何外部依赖（仓储 / 会话 / 时钟）；所有聚合由调用方加载后传入。
    """

    MAX_ACTIVE_RESERVATIONS = 3  # BR-011

    @staticmethod
    def enqueue(
        title: BookTitle,
        reader: Reader,
        reader_active_reservations: List[Reservation],
        now: datetime,
    ) -> Reservation:
        """预约入队（UC-014 基本事件流）。

        校验顺序（任一失败抛对应异常）：
          1. 标题下无 AVAILABLE 副本（BR-008）
          2. 该读者有效预约（WAITING/READY）数 < 3（BR-011）
          3. 该读者对该标题无重复有效预约（Q6）
        """
        # 1. 仅当标题下无 AVAILABLE 副本时才允许预约
        if title.has_available_item():
            raise ReservationNotAllowed(reason="AVAILABLE_EXISTS")

        # 2. 有效预约（WAITING/READY）< 上限
        active = [
            r
            for r in reader_active_reservations
            if r.status in (ReservationStatus.WAITING, ReservationStatus.READY)
        ]
        if len(active) >= ReservationQueue.MAX_ACTIVE_RESERVATIONS:
            raise ReservationNotAllowed(reason="LIMIT_REACHED")

        # 3. 同标题无重复有效预约
        for r in active:
            if r.title_id == title.id:
                raise ReservationNotAllowed(reason="DUPLICATE")

        return Reservation(
            id=None,
            reader_id=reader.id,
            title_id=title.id,
            created_at=now,
            status=ReservationStatus.WAITING,
            ready_at=None,
            expire_at=None,
        )

    @staticmethod
    def next_in_line(reservations: List[Reservation]) -> Optional[Reservation]:
        """FIFO 队首 WAITING 预约（按 created_at 升序）；列表为空则 None。"""
        waiting = [r for r in reservations if r.status == ReservationStatus.WAITING]
        if not waiting:
            return None
        return min(waiting, key=lambda r: r.created_at)

    @staticmethod
    def allocate(
        title: BookTitle,
        reservations: List[Reservation],
        item: LibraryItem,
        now: datetime,
    ) -> Optional[Reservation]:
        """到书分配（BR-009、BR-010）。

        从 reservations 中取 WAITING 且 created_at 最小的一条置 READY
        （保留期 3 天），副本置 RESERVED；无排队者返回 None（调用方将副本置
        AVAILABLE）。reservations 由调用方注入（book_title_mapper 不 eager-load
        集合，见 enqueue 同样的数据注入模式）。
        """
        reservation = ReservationQueue.next_in_line(reservations)
        if reservation is None:
            return None
        reservation.mark_ready(now)
        item.mark_reserved()
        return reservation

    @staticmethod
    def release_expired(
        title: BookTitle,
        reservations: List[Reservation],
        now: datetime,
    ) -> List[Reservation]:
        """保留期超时释放（BR-010）。

        从 reservations 中筛选所有 status=READY 且 is_expired(now) 的预约并取消，
        将副本释放给队列下一位 WAITING（mark_ready）；不产生罚款（Q12、E15）。
        返回被取消的预约列表。reservations 由调用方注入。
        """
        expired = [
            r
            for r in reservations
            if r.status == ReservationStatus.READY and r.is_expired(now)
        ]
        for r in expired:
            r.cancel(reason="EXPIRED")
        # 释放副本给队列下一位（仅当有预约超时被取消时）
        nxt = ReservationQueue.next_in_line(reservations)
        if expired and nxt is not None:
            nxt.mark_ready(now)
        return expired
