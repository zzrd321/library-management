"""BorrowCardRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.2、§4（uq_cards_active_reader 部分唯一索引）；
T-03b 计划 B 约束（deleted=0 过滤）。
issued_at / updated_at 由领域实体必填持有（T-02b BorrowCard 构造即要求），mapper 直接读取，
本层依建议 2 省略防御性注入，保持简洁。事务边界（C 约束）：不 commit/rollback。
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from src.domain.model import BorrowCard
from src.domain.repository.borrow_card_repository import BorrowCardRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import borrow_card_to_domain, borrow_card_to_orm
from src.infrastructure.orm_models.borrow_card import BorrowCardORM
from ._base import persist


class BorrowCardRepositoryImpl(BorrowCardRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, card_id: int) -> Optional[BorrowCard]:
        orm = (
            self._session.query(BorrowCardORM)
            .filter_by(id=card_id, deleted=0)
            .first()
        )
        return borrow_card_to_domain(orm) if orm else None

    def find_by_card_no(self, card_no: str) -> Optional[BorrowCard]:
        orm = (
            self._session.query(BorrowCardORM)
            .filter_by(card_no=card_no, deleted=0)
            .first()
        )
        return borrow_card_to_domain(orm) if orm else None

    def find_active_by_reader(self, reader_id: int) -> Optional[BorrowCard]:
        orm = (
            self._session.query(BorrowCardORM)
            .filter_by(reader_id=reader_id, status="ACTIVE", deleted=0)
            .first()
        )
        return borrow_card_to_domain(orm) if orm else None

    def save(self, card: BorrowCard) -> BorrowCard:
        orm = borrow_card_to_orm(card)
        persistent = persist(self._session, orm, BorrowCardORM)
        return borrow_card_to_domain(persistent)
