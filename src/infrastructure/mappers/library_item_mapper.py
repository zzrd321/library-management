"""LibraryItemORM ↔ LibraryItem 双向转换（STI：item_type 判别列）。

依据：specs/13-database-design.md §7.2；specs/05-domain-model.md §7。
- to_domain：经 LibraryItemFactory 按 item_type 重建 Book / Magazine / Thesis；
  barcode(str) → Barcode；status / deleted 经 **extra 透传给 LibraryItem.__init__。
  必传 orm.id（D-sti 修正2）。
- to_orm：按 isinstance 回填 language / edition / issue_no / advisor / awarding_unit / degree，
  并将无关子类列置 NULL。
"""

from __future__ import annotations

from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemStatus, ItemType
from src.domain.factory import LibraryItemFactory
from src.domain.model import Book, LibraryItem, Magazine, Thesis
from src.infrastructure.orm_models.library_item import LibraryItemORM

_BOOK_TYPES = (ItemType.CHINESE_BOOK, ItemType.FOREIGN_BOOK)
_MAG_TYPES = (ItemType.CHINESE_MAGAZINE, ItemType.FOREIGN_MAGAZINE)


def to_domain(orm: LibraryItemORM) -> LibraryItem:
    item_type = ItemType(orm.item_type)
    extra: dict = {"status": ItemStatus(orm.status), "deleted": bool(orm.deleted)}
    if item_type in _BOOK_TYPES:
        extra["edition"] = orm.edition
    elif item_type in _MAG_TYPES:
        extra["issue_no"] = orm.issue_no
    elif item_type == ItemType.THESIS:
        extra["advisor"] = orm.advisor
        extra["awarding_unit"] = orm.awarding_unit
        extra["degree"] = orm.degree
    return LibraryItemFactory.create(
        item_type=item_type,
        item_id=orm.id,
        barcode=Barcode(orm.barcode),
        location=orm.location or "",
        title_id=orm.title_id,
        **extra,
    )


def to_orm(item: LibraryItem) -> LibraryItemORM:
    is_book = isinstance(item, Book)
    is_mag = isinstance(item, Magazine)
    is_thesis = isinstance(item, Thesis)
    return LibraryItemORM(
        id=item.id,
        barcode=str(item.barcode),
        title_id=item.title_id,
        item_type=item.item_type().value,
        status=item.status.value,
        location=item.location,
        language=(item.language.value if (is_book or is_mag) else None),
        edition=(item.edition if is_book else None),
        issue_no=(item.issue_no if is_mag else None),
        advisor=(item.advisor if is_thesis else None),
        awarding_unit=(item.awarding_unit if is_thesis else None),
        degree=(item.degree if is_thesis else None),
        deleted=int(item.deleted),
    )
