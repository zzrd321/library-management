"""BorrowCardORM ↔ BorrowCard 双向转换（无继承，直接映射）。

依据：specs/13-database-design.md §2.2；BR-012（状态机在实体内）。
issued_at / updated_at 为 DATE 列（T07），与实体持有的 date 直接互转，不再经过 ISO 字符串。
"""

from __future__ import annotations

from src.domain.common.enums import CardStatus
from src.domain.model import BorrowCard
from src.infrastructure.orm_models.borrow_card import BorrowCardORM


def to_domain(orm: BorrowCardORM) -> BorrowCard:
    return BorrowCard(
        id=orm.id,
        reader_id=orm.reader_id,
        card_no=orm.card_no,
        issued_at=orm.issued_at,
        status=CardStatus(orm.status),
        updated_at=orm.updated_at,
        deleted=bool(orm.deleted),
    )


def to_orm(card: BorrowCard) -> BorrowCardORM:
    return BorrowCardORM(
        id=card.id,
        reader_id=card.reader_id,
        card_no=card.card_no,
        status=card.status.value,
        issued_at=card.issued_at,
        updated_at=card.updated_at,
        deleted=int(card.deleted),
    )
