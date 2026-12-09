"""借阅证实体与状态机（BR-001、BR-012、BR-014）。

依据：specs/05-domain-model.md §3.4；specs/02-requirements.md BR-012、BR-014；
specs/13-database-design.md §4（uq_cards_active_reader 唯一索引条件 WHERE deleted = 0 AND status <> 'CANCELLED'）。
状态机封装于实体内，禁止外部直接赋值 status。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from src.domain.common.enums import CardStatus
from src.domain.common.errors import ValidationError


class BorrowCard:
    def __init__(
        self,
        id: Optional[int],
        reader_id: int,
        card_no: str,
        issued_at: date,
        status: CardStatus = CardStatus.ACTIVE,
        updated_at: Optional[date] = None,
        deleted: bool = False,
    ) -> None:
        self._id = id
        self._reader_id = reader_id
        self._card_no = card_no
        self._issued_at = issued_at
        self._status = status
        self._updated_at = updated_at if updated_at is not None else issued_at
        self._deleted = deleted

    # ---- 属性 ----
    @property
    def id(self) -> Optional[int]:
        return self._id

    @property
    def reader_id(self) -> int:
        return self._reader_id

    @property
    def card_no(self) -> str:
        return self._card_no

    @property
    def issued_at(self) -> date:
        return self._issued_at

    @property
    def status(self) -> CardStatus:
        return self._status

    @property
    def updated_at(self) -> date:
        return self._updated_at

    @property
    def deleted(self) -> bool:
        return self._deleted

    # ---- 状态机 ----
    def issue(self, card_no: str) -> None:
        """办理 / 重发：状态置 ACTIVE。"""
        self._card_no = card_no
        self._status = CardStatus.ACTIVE

    def _touch(self, today: Optional[date]) -> None:
        """状态变更日期（T14）：由调用方经 Clock 注入，实体不感知系统时间。"""
        if today is not None:
            self._updated_at = today

    def report_lost(self, today: Optional[date] = None) -> None:
        if self._status != CardStatus.ACTIVE:
            raise ValidationError("only an ACTIVE card can be reported lost")
        self._status = CardStatus.LOST
        self._touch(today)

    def freeze(self, today: Optional[date] = None) -> None:
        if self._status != CardStatus.ACTIVE:
            raise ValidationError("only an ACTIVE card can be frozen")
        self._status = CardStatus.FROZEN
        self._touch(today)

    def restore(self, today: Optional[date] = None) -> None:
        """挂失/冻结后恢复为 ACTIVE（注销为终态，不可恢复）。"""
        if self._status not in (CardStatus.LOST, CardStatus.FROZEN):
            raise ValidationError("only a LOST or FROZEN card can be restored")
        self._status = CardStatus.ACTIVE
        self._touch(today)

    def cancel(self, today: Optional[date] = None) -> None:
        """注销：置 CANCELLED（终态）。仅置状态，不动 deleted。

        理由：13-database-design uq_cards_active_reader 唯一索引条件为
        WHERE deleted = 0 AND status <> 'CANCELLED'，注销证应保留 deleted = 0。
        """
        if self._status == CardStatus.CANCELLED:
            raise ValidationError("card already cancelled")
        self._status = CardStatus.CANCELLED
        self._touch(today)

    def is_borrowable(self) -> bool:
        """仅 ACTIVE 可借书（BR-012）。"""
        return self._status == CardStatus.ACTIVE

    def is_returnable(self) -> bool:
        """挂失/冻结/注销仍允许归还（BR-012）。"""
        return self._status in (
            CardStatus.ACTIVE,
            CardStatus.LOST,
            CardStatus.FROZEN,
            CardStatus.CANCELLED,
        )
