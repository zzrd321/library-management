"""BookTitleORM ↔ BookTitle 双向转换。

依据：specs/13-database-design.md §2.5；D-修正3（不 eager-load 集合）。
to_domain 只映射标题自身字段，items=[] / reservations=[] 留空；集合的加载
（如 find_available_by_title）与 has_available_item 的判定交由 T-03b Repository
通过 SQL 聚合查询完成，不靠内存集合。isbn(str) → ISBN。
"""

from __future__ import annotations

from typing import Optional

from src.domain.common.enums import ItemType
from src.domain.common.isbn import ISBN
from src.domain.model import BookTitle
from src.infrastructure.orm_models.book_title import BookTitleORM


def to_domain(orm: BookTitleORM) -> BookTitle:
    return BookTitle(
        id=orm.id,
        title=orm.title,
        authors=orm.authors,
        isbn=orm.isbn,  # BookTitle.__init__ 内部将 str 包装为 ISBN
        publisher=orm.publisher,
        category_code=orm.category_code,
        item_type=ItemType(orm.item_type) if orm.item_type else None,
        items=[],
        reservations=[],
        deleted=bool(orm.deleted),
    )


def to_orm(title: BookTitle) -> BookTitleORM:
    return BookTitleORM(
        id=title.id,
        title=title.title,
        authors=title.authors,
        isbn=str(title.isbn),
        publisher=title.publisher,
        category_code=title.category_code,
        item_type=title.item_type.value if title.item_type else None,
        deleted=int(title.deleted),
    )
