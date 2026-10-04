"""预约记录实体与状态机（BR-008~BR-011、BR-012）。

依据：specs/05-domain-model.md §3.11；specs/02-requirements.md BR-010（保留期 3 天）、BR-011（上限 3）。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from src.domain.common.enums import ReservationStatus
from src.domain.common.errors import ValidationError


class Reservation:
    def __init__(
        self,
        id: Optional[int],
        reader_id: int,
        title_id: int,
        created_at: datetime,
        status: ReservationStatus = ReservationStatus.WAITING,
        ready_at: Optional[datetime] = None,
        expire_at: Optional[datetime] = None,
    ) -> None:
        self._id = id
        self._reader_id = reader_id
        self._title_id = title_id
        self._created_at = created_at
        self._status = status
        self._ready_at = ready_at
        self._expire_at = expire_at
        self._cancel_reason = None

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def reader_id(self) -> int:
        return self._reader_id

    @property
    def title_id(self) -> int:
        return self._title_id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def status(self) -> ReservationStatus:
        return self._status

    @property
    def ready_at(self) -> Optional[datetime]:
        return self._ready_at

    @property
    def expire_at(self) -> Optional[datetime]:
        return self._expire_at

    # ---- 状态机 ----
    def mark_ready(self, ready_time: datetime) -> None:
        """到书分配：置 READY，保留期 = ready_time + 3 天（BR-010）。"""
        if self._status != ReservationStatus.WAITING:
            raise ValidationError("only WAITING reservation can be marked ready")
        self._status = ReservationStatus.READY
        self._ready_at = ready_time
        self._expire_at = ready_time + timedelta(days=3)

    def is_expired(self, now: datetime) -> bool:
        """保留期内未取（READY 且 now > expire_at）即超时（BR-010）。"""
        return self._status == ReservationStatus.READY and now > self._expire_at

    def cancel(self, reason: str) -> None:
        """取消（重复/超时释放，不产生罚款，BR-010）。reason 仅作记录，不计入公开属性。"""
        self._status = ReservationStatus.CANCELLED
        self._cancel_reason = reason

    def fulfill(self) -> None:
        """读者取书 / 转为借阅（READY → FULFILLED）。"""
        if self._status != ReservationStatus.READY:
            raise ValidationError("only READY reservation can be fulfilled")
        self._status = ReservationStatus.FULFILLED
