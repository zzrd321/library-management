"""BorrowCard 状态机单测（BR-012、BR-014）。"""

from __future__ import annotations

from datetime import date

import pytest

from src.domain.common.enums import CardStatus
from src.domain.common.errors import ValidationError
from src.domain.model.borrow_card import BorrowCard


def _card() -> BorrowCard:
    return BorrowCard(id=1, reader_id=1, card_no="C1", issued_at=date(2026, 1, 1))


def test_issue_is_active() -> None:
    card = _card()
    card.issue("C2")
    assert card.status == CardStatus.ACTIVE
    assert card.card_no == "C2"
    assert card.is_borrowable() is True


def test_report_lost() -> None:
    card = _card()
    card.report_lost()
    assert card.status == CardStatus.LOST
    assert card.is_borrowable() is False
    assert card.is_returnable() is True


def test_freeze() -> None:
    card = _card()
    card.freeze()
    assert card.status == CardStatus.FROZEN
    assert card.is_borrowable() is False
    assert card.is_returnable() is True


def test_cancel_only_sets_status_not_deleted() -> None:
    card = _card()
    card.cancel()
    assert card.status == CardStatus.CANCELLED
    assert card.deleted is False  # 注销不动 deleted（uq_cards_active_reader 索引条件）
    assert card.is_borrowable() is False
    assert card.is_returnable() is True


def test_illegal_transitions_raise() -> None:
    # 非 ACTIVE 不能挂失/冻结
    card = _card()
    card.report_lost()
    with pytest.raises(ValidationError):
        card.report_lost()
    with pytest.raises(ValidationError):
        card.freeze()
    # 重复注销抛错
    card2 = _card()
    card2.cancel()
    with pytest.raises(ValidationError):
        card2.cancel()
