"""BookTitleRepository 实现（SQLAlchemy）。

依据：specs/13-database-design.md §2.5；T-03b 计划 A 约束（created_at 注入）、B 约束（deleted=0）。
关键：BookTitle 领域实体无 created_at 字段（05-domain-model.md §3.5），
book_title_mapper.to_orm 不写该列 → 本 Repository 在 to_orm 后直接对 ORM 对象注入
clock.now().isoformat()（String(19)）。"时间戳注入发生在 ORM 层，不在领域层"。
save 仅写标题自身字段，不写 items/reservations 集合（D-修正3）。事务边界（C 约束）：不 commit/rollback。
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.domain.common.enums import ItemType
from src.domain.model import BookTitle
from src.domain.repository.book_title_repository import BookTitleRepository
from src.infrastructure.clock import Clock
from src.infrastructure.mappers import book_title_to_domain, book_title_to_orm
from src.infrastructure.orm_models.book_title import BookTitleORM
from ._base import persist


class BookTitleRepositoryImpl(BookTitleRepository):
    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, title_id: int) -> Optional[BookTitle]:
        orm = (
            self._session.query(BookTitleORM)
            .filter_by(id=title_id, deleted=0)
            .first()
        )
        return book_title_to_domain(orm) if orm else None

    def _filtered_query(
        self,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
    ):
        """构造 find_by_keyword / count_by_keyword 共用的过滤查询（T10 分页契约）。"""
        query = self._session.query(BookTitleORM).filter_by(deleted=0)
        if keyword:
            like = f"%{keyword}%"
            query = query.filter(
                or_(BookTitleORM.title.like(like), BookTitleORM.authors.like(like))
            )
        if isbn:
            query = query.filter(BookTitleORM.isbn == isbn)
        if category_code:
            query = query.filter(BookTitleORM.category_code == category_code)
        if item_type is not None:
            query = query.filter(BookTitleORM.item_type == item_type.value)
        return query

    def find_by_keyword(
        self,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
        page: int,
        size: int,
    ) -> List[BookTitle]:
        query = self._filtered_query(keyword, isbn, category_code, item_type)
        query = query.order_by(BookTitleORM.id.asc()).limit(size).offset((page - 1) * size)
        return [book_title_to_domain(orm) for orm in query.all()]

    def count_by_keyword(
        self,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
    ) -> int:
        return self._filtered_query(keyword, isbn, category_code, item_type).count()

    def save(self, title: BookTitle) -> BookTitle:
        orm = book_title_to_orm(title)
        # 方案 A：领域实体无 created_at，直接在 ORM 层注入（String(19) datetime）。
        if not orm.created_at:
            orm.created_at = self._clock.now()
        persistent = persist(self._session, orm, BookTitleORM)
        return book_title_to_domain(persistent)
