"""图书标题与馆藏副本查询读模型（T15）。

依据：`docs/api/T10-接口契约-v1.md` §5.3；`docs/team/D-D1-接口适配层草案.md` §2
（TitleItem / ItemDetail）。

只读查询集中在此，便于「列表先查主表、再批量查统计」避免 N+1；写路径仍走既有 Repository。
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from src.infrastructure.orm_models.book_title import BookTitleORM
from src.infrastructure.orm_models.library_item import LibraryItemORM
from src.infrastructure.orm_models.reservation import ReservationORM

_ACTIVE_RESERVATION_STATUSES = ("WAITING", "READY")


class CatalogQueryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ------------------------------------------------------------------ 标题
    def item_counts(self, title_ids: list[int]) -> dict[int, tuple[int, int]]:
        """批量返回 {title_id: (在藏副本数, 可借副本数)}，均排除逻辑删除副本。"""
        if not title_ids:
            return {}
        rows = (
            self._session.query(
                LibraryItemORM.title_id,
                func.count(LibraryItemORM.id),
                func.sum(
                    case(
                        (LibraryItemORM.status == "AVAILABLE", 1),
                        else_=0,
                    )
                ),
            )
            .filter(
                LibraryItemORM.title_id.in_(title_ids),
                LibraryItemORM.deleted == 0,
            )
            .group_by(LibraryItemORM.title_id)
            .all()
        )
        return {
            title_id: (int(total), int(available or 0))
            for title_id, total, available in rows
        }

    def title_detail(self, title_id: int) -> Optional[dict]:
        title = (
            self._session.query(BookTitleORM)
            .filter(BookTitleORM.id == title_id, BookTitleORM.deleted == 0)
            .first()
        )
        if title is None:
            return None
        total, available = self.item_counts([title_id]).get(title_id, (0, 0))
        return {
            "title_id": title.id,
            "title": title.title,
            "authors": title.authors,
            "isbn": title.isbn,
            "publisher": title.publisher,
            "category_code": title.category_code,
            "item_type": title.item_type,
            "item_count": total,
            "available_count": available,
        }

    def item_count(self, title_id: int) -> int:
        """在藏副本数（排除逻辑删除），用于「有副本不可删标题」。"""
        return (
            self._session.query(func.count(LibraryItemORM.id))
            .filter(LibraryItemORM.title_id == title_id, LibraryItemORM.deleted == 0)
            .scalar()
            or 0
        )

    # ------------------------------------------------------------------ 副本
    def list_items(
        self,
        title_id: int,
        *,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[dict], int]:
        query = (
            self._session.query(LibraryItemORM, BookTitleORM)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .filter(LibraryItemORM.title_id == title_id, LibraryItemORM.deleted == 0)
        )
        if status:
            query = query.filter(LibraryItemORM.status == status)
        total = query.count()
        rows = (
            query.order_by(LibraryItemORM.id.asc())
            .limit(size)
            .offset((page - 1) * size)
            .all()
        )
        return [self._item_row(item, title) for item, title in rows], total

    def item_detail(self, item_id: int) -> Optional[dict]:
        row = (
            self._session.query(LibraryItemORM, BookTitleORM)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .filter(LibraryItemORM.id == item_id, LibraryItemORM.deleted == 0)
            .first()
        )
        if row is None:
            return None
        return self._item_row(*row)

    def item_by_barcode(self, barcode: str) -> Optional[dict]:
        row = (
            self._session.query(LibraryItemORM, BookTitleORM)
            .join(BookTitleORM, LibraryItemORM.title_id == BookTitleORM.id)
            .filter(LibraryItemORM.barcode == barcode, LibraryItemORM.deleted == 0)
            .first()
        )
        if row is None:
            return None
        return self._item_row(*row)

    def has_active_reservation(self, title_id: int) -> bool:
        """标题下是否存在有效预约（WAITING/READY），剔旧前校验用。"""
        return (
            self._session.query(ReservationORM.id)
            .filter(
                ReservationORM.title_id == title_id,
                ReservationORM.status.in_(_ACTIVE_RESERVATION_STATUSES),
            )
            .first()
            is not None
        )

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _item_row(item: LibraryItemORM, title: BookTitleORM) -> dict:
        return {
            "item_id": item.id,
            "barcode": item.barcode,
            "status": item.status,
            "title_id": item.title_id,
            "title": title.title,
            "authors": title.authors,
            "item_type": item.item_type,
            "location": item.location,
            "language": item.language,
            "edition": item.edition,
            "issue_no": item.issue_no,
            "advisor": item.advisor,
            "awarding_unit": item.awarding_unit,
            "degree": item.degree,
            "deleted": item.deleted,
        }
