"""图书标题与馆藏应用服务（UC-006 / UC-008 / UC-010）。

依据：specs/09-design-model.md §2.2 / §3.6 / §3.7；specs/14-api-spec.md §2.3/§2.9/§2.10。
职责顺序：require_role → 加载聚合 → 业务校验（唯一性/一致性）→ 经 Factory 构造
→ 持久化（commit）→ 返回实体。一个方法 = 一个事务。
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from src.application.errors import PermissionDeniedError
from src.domain.common.barcode import Barcode
from src.domain.common.enums import ItemType, Language, Role
from src.domain.common.errors import EntityNotFoundError, ValidationError
from src.domain.factory import LibraryItemFactory
from src.domain.model import BookTitle, LibraryItem
from src.domain.repository.book_title_repository import BookTitleRepository
from src.domain.repository.library_item_repository import LibraryItemRepository
from src.infrastructure.clock import Clock
from src.infrastructure.repositories.book_title_repository import BookTitleRepositoryImpl
from src.infrastructure.repositories.library_item_repository import LibraryItemRepositoryImpl


def _require_role(operator_role: Role, *allowed: Role) -> None:
    if operator_role not in allowed:
        raise PermissionDeniedError(
            f"role {operator_role.value} is not allowed for this operation"
        )


def _expected_language(item_type: ItemType) -> Optional[Language]:
    """由 item_type 推导期望语言（THESIS 不需要语言）。

    与 LibraryItemFactory._LANGUAGE_BY_ITEM_TYPE 保持一致，用于
    language 与 item_type 一致性校验（specs 14-api-spec §2.10）。
    """
    if item_type in (ItemType.CHINESE_BOOK, ItemType.CHINESE_MAGAZINE):
        return Language.CHINESE
    if item_type in (ItemType.FOREIGN_BOOK, ItemType.FOREIGN_MAGAZINE):
        return Language.FOREIGN
    return None  # THESIS 不需要 language


class CatalogService:
    def __init__(self, session, clock: Clock) -> None:
        self._session = session
        self._clock = clock
        self._title_repo: BookTitleRepository = BookTitleRepositoryImpl(session, clock)
        self._item_repo: LibraryItemRepository = LibraryItemRepositoryImpl(session, clock)

    def create_title(
        self,
        operator_id: int,
        operator_role: Role,
        title: str,
        authors: Optional[str],
        isbn: Optional[str],
        publisher: Optional[str],
        category_code: Optional[str],
        item_type: ItemType,
    ) -> BookTitle:
        _require_role(operator_role, Role.LIBRARIAN, Role.SYSTEM_ADMIN)

        title_entity = BookTitle(
            id=None,
            title=title,
            authors=authors if authors is not None else "",
            isbn=isbn,
            publisher=publisher,
            category_code=category_code,
            item_type=item_type,
            items=[],
            reservations=[],
            deleted=False,
        )
        try:
            saved = self._title_repo.save(title_entity)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved

    def add_item(
        self,
        operator_id: int,
        operator_role: Role,
        title_id: int,
        barcode: str,
        location: str,
        item_type: ItemType,
        language: Optional[Language] = None,
        edition: Optional[str] = None,
        issue_no: Optional[str] = None,
        advisor: Optional[str] = None,
        awarding_unit: Optional[str] = None,
        degree: Optional[str] = None,
    ) -> LibraryItem:
        _require_role(operator_role, Role.LIBRARIAN, Role.SYSTEM_ADMIN)

        title = self._title_repo.get_by_id(title_id)
        if title is None:
            raise EntityNotFoundError(f"title {title_id} not found")

        # item_type 必须与标题一致
        if item_type != title.item_type:
            raise ValidationError("item_type does not match the title item_type")

        # language 与 item_type 一致性（THESIS 不需要 language）
        expected = _expected_language(item_type)
        if language is not None and language != expected:
            raise ValidationError("language is inconsistent with item_type")

        # barcode 全局唯一
        if self._item_repo.exists_by_barcode(barcode):
            raise ValidationError(
                "barcode already exists",
                details={"reason": "DUPLICATE_KEY"},
            )

        extra = {}
        if item_type in (ItemType.CHINESE_BOOK, ItemType.FOREIGN_BOOK):
            extra["edition"] = edition
        elif item_type in (ItemType.CHINESE_MAGAZINE, ItemType.FOREIGN_MAGAZINE):
            extra["issue_no"] = issue_no
        elif item_type == ItemType.THESIS:
            extra["advisor"] = advisor
            extra["awarding_unit"] = awarding_unit
            extra["degree"] = degree

        # 经 Factory 构造（language 由 item_type 自动推导，此处不传）
        item = LibraryItemFactory.create(
            item_type=item_type,
            barcode=Barcode(barcode),
            location=location,
            title_id=title_id,
            **extra,
        )
        try:
            saved = self._item_repo.save(item)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return saved

    def search_titles(
        self,
        operator_id: int,
        operator_role: Role,
        keyword: Optional[str],
        isbn: Optional[str],
        category_code: Optional[str],
        item_type: Optional[ItemType],
        page: int = 1,
        size: int = 20,
    ) -> List[Tuple[BookTitle, int]]:
        _require_role(operator_role, Role.READER, Role.LIBRARIAN, Role.SYSTEM_ADMIN)

        titles = self._title_repo.find_by_keyword(
            keyword, isbn, category_code, item_type, page, size
        )
        results: List[Tuple[BookTitle, int]] = []
        for t in titles:
            available = self._item_repo.find_available_by_title(t.id)
            results.append((t, len(available)))
        return results
