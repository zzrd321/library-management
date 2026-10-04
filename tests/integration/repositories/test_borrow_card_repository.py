"""BorrowCardRepository 集成测试。

覆盖：save + find_active_by_reader、CANCELLED 借阅证不出现在 active 查询、
同一读者两张 ACTIVE 借阅证 → IntegrityError（uq_cards_active_reader 部分唯一索引）。
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from src.domain.common.enums import CardStatus
from src.domain.model import BorrowCard
from src.infrastructure.clock import FixedClock
from src.infrastructure.repositories import BorrowCardRepositoryImpl


def _make_card(card_no: str, reader_id: int, status=CardStatus.ACTIVE) -> BorrowCard:
    return BorrowCard(
        id=None,
        reader_id=reader_id,
        card_no=card_no,
        issued_at=date(2026, 9, 1),
        status=status,
    )


def test_save_and_find_active_by_reader(session):
    repo = BorrowCardRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_card("C1001", reader_id=1))

    active = repo.find_active_by_reader(1)
    assert active is not None
    assert active.card_no == "C1001"
    assert active.status == CardStatus.ACTIVE


def test_cancelled_card_not_in_active(session):
    repo = BorrowCardRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_card("C2001", reader_id=2, status=CardStatus.ACTIVE))
    repo.save(_make_card("C2002", reader_id=2, status=CardStatus.CANCELLED))

    active = repo.find_active_by_reader(2)
    assert active is not None
    assert active.card_no == "C2001"  # CANCELLED 证被排除


def test_two_active_cards_same_reader_raises(session):
    repo = BorrowCardRepositoryImpl(session, FixedClock(date(2026, 9, 1)))
    repo.save(_make_card("C3001", reader_id=3))

    with pytest.raises(IntegrityError):
        repo.save(_make_card("C3002", reader_id=3))
    session.rollback()
